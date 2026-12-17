"""
CraftConnect – Supabase REST & Storage Backend Client
Connects Flask directly to Supabase PostgreSQL (via PostgREST) and Supabase Storage.
"""

import json
import os
import urllib.error
import urllib.parse
import urllib.request


def _load_dotenv():
    """Load key=value pairs from the project or backend .env file."""
    backend_dir = os.path.dirname(os.path.abspath(__file__))
    project_dir = os.path.dirname(backend_dir)
    filepath = next(
        (path for path in (
            os.path.join(project_dir, '.env'),
            os.path.join(backend_dir, '.env'),
        ) if os.path.exists(path)),
        None,
    )
    if filepath is None:
        return
    with open(filepath, 'r', encoding='utf-8') as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            key, value = line.split('=', 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value


_load_dotenv()


class SupabaseError(Exception):
    """Raised when a Supabase REST or Storage API call fails."""

    def __init__(self, status, message, code=None):
        super().__init__(message)
        self.status = status
        self.message = message
        self.code = code


class Row(dict):
    """Dict subclass supporting attribute access (like sqlite3.Row + Jinja dot syntax)."""

    def __getattr__(self, name):
        try:
            return self[name]
        except KeyError as exc:
            raise AttributeError(name) from exc

    def __setattr__(self, name, value):
        self[name] = value


def _normalize_row(item):
    """Convert raw PostgREST JSON dict into a template-friendly Row."""
    if not isinstance(item, dict):
        return item
    row = Row()
    for k, v in item.items():
        if isinstance(v, dict):
            row[k] = _normalize_row(v)
        elif isinstance(v, list):
            row[k] = [_normalize_row(x) for x in v]
        elif k == 'created_at' and isinstance(v, str):
            row[k] = v.replace('T', ' ')
        else:
            row[k] = v
    return row


class SupabaseClient:
    """Lightweight client for Supabase PostgREST & Storage APIs."""

    def __init__(self):
        self.url = os.environ.get('SUPABASE_URL', '').strip().rstrip('/')
        service_key = os.environ.get('SUPABASE_SERVICE_ROLE_KEY', '').strip()
        anon_key = os.environ.get('SUPABASE_ANON_KEY', '').strip()
        if not self.url:
            raise RuntimeError('SUPABASE_URL must be configured.')
        if not (service_key or anon_key):
            raise RuntimeError(
                'Configure SUPABASE_SERVICE_ROLE_KEY or SUPABASE_ANON_KEY.'
            )
        self.key = service_key or anon_key
        self.storage_bucket = os.environ.get('SUPABASE_STORAGE_BUCKET', 'craft-assets')

    def _headers(self, extra=None):
        headers = {
            'apikey': self.key,
            'Content-Type': 'application/json',
            'Accept': 'application/json',
        }
        # Legacy JWT keys (eyJ...) require Authorization header; sb_* keys use apikey directly.
        if self.key.startswith('eyJ'):
            headers['Authorization'] = f'Bearer {self.key}'
        if extra:
            headers.update(extra)
        return headers

    def _request(self, method, path, params=None, body=None, extra_headers=None):
        url = f'{self.url}{path}'
        if params:
            # Support list of tuples or dict so repeated keys like multiple filters work
            query_str = urllib.parse.urlencode(params, doseq=True)
            url = f'{url}?{query_str}'

        data = None
        if body is not None:
            data = json.dumps(body).encode('utf-8') if not isinstance(body, (bytes, bytearray)) else body

        req = urllib.request.Request(
            url, data=data, headers=self._headers(extra_headers), method=method
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                raw = resp.read()
                resp_headers = {k.lower(): v for k, v in resp.headers.items()}
                if not raw:
                    return None, resp_headers
                return json.loads(raw.decode('utf-8')), resp_headers
        except urllib.error.HTTPError as err:
            raw_err = err.read().decode('utf-8', errors='replace')
            code = None
            msg = raw_err
            try:
                err_json = json.loads(raw_err)
                code = err_json.get('code')
                msg = err_json.get('message') or err_json.get('error') or raw_err
            except ValueError:
                pass
            raise SupabaseError(err.code, msg, code=code) from err

    def select(self, table, columns='*', filters=None, order=None, limit=None, single=False):
        params = [('select', columns)]
        if filters:
            if isinstance(filters, dict):
                params.extend(filters.items())
            else:
                params.extend(filters)
        if order:
            params.append(('order', order))
        if limit is not None:
            params.append(('limit', str(limit)))

        data, _ = self._request('GET', f'/rest/v1/{table}', params=params)
        rows = [_normalize_row(r) for r in (data or [])]
        if single:
            return rows[0] if rows else None
        return rows

    def count(self, table, filters=None):
        params = [('select', 'id')]
        if filters:
            if isinstance(filters, dict):
                params.extend(filters.items())
            else:
                params.extend(filters)

        _, headers = self._request(
            'HEAD',
            f'/rest/v1/{table}',
            params=params,
            extra_headers={'Prefer': 'count=exact'},
        )
        content_range = headers.get('content-range', '')
        if '/' in content_range:
            total_part = content_range.split('/')[-1]
            if total_part.isdigit():
                return int(total_part)
        return 0

    def insert(self, table, data):
        rows, _ = self._request(
            'POST',
            f'/rest/v1/{table}',
            body=data,
            extra_headers={'Prefer': 'return=representation'},
        )
        if isinstance(rows, list):
            return _normalize_row(rows[0]) if rows else None
        return _normalize_row(rows)

    def update(self, table, data, filters):
        params = list(filters.items()) if isinstance(filters, dict) else list(filters)
        rows, _ = self._request(
            'PATCH',
            f'/rest/v1/{table}',
            params=params,
            body=data,
            extra_headers={'Prefer': 'return=representation'},
        )
        return [_normalize_row(r) for r in (rows or [])]

    def delete(self, table, filters):
        params = list(filters.items()) if isinstance(filters, dict) else list(filters)
        self._request(
            'DELETE',
            f'/rest/v1/{table}',
            params=params,
            extra_headers={'Prefer': 'return=minimal'},
        )

    def upload_storage(self, object_path, file_bytes, content_type='application/octet-stream'):
        """Upload a file to Supabase Storage and return its public URL."""
        encoded_path = urllib.parse.quote(object_path.lstrip('/'), safe='/')
        endpoint = f'/storage/v1/object/{self.storage_bucket}/{encoded_path}'
        headers = {
            'Content-Type': content_type or 'application/octet-stream',
            'x-upsert': 'true',
        }
        self._request('POST', endpoint, body=file_bytes, extra_headers=headers)
        return f'{self.url}/storage/v1/object/public/{self.storage_bucket}/{encoded_path}'


sb = SupabaseClient()
