"""The API as the browser tests run it: the per-address rate limits are switched off, because the
whole suite registers and starts runs from one address. The backend's own tests cover the limits."""
from ngj_api import auth, proceedings
from ngj_api.main import app

for limit in (auth._limit, proceedings._start_limit):
    app.dependency_overrides[limit] = lambda: None
