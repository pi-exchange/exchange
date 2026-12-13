"""Idempotent setup of explicitly public, disposable classroom accounts via the API."""
from pathlib import Path
import runpy

call = runpy.run_path(str(Path(__file__).with_name('check-release.py')))['call']

PASSWORD = 'UniversityDemo123!'
for name in ('alice', 'bob'):
    email = name + '@pi-exchange.example'
    try:
        result = call('auth/register', {'email': email, 'password': PASSWORD, 'country': 'RS'})
    except AssertionError as error:
        # Registration may already exist; login still validates its actual credentials.
        result = call('auth/login', {'email': email, 'password': PASSWORD})
    token = result['accessToken']
    call('faucet', {}, token, '66666666-6666-4666-8666-666666666601')
    for asset, amount, key in [('USDT', '1000', '66666666-6666-4666-8666-666666666602'),
                               ('BTC', '1', '66666666-6666-4666-8666-666666666603')]:
        call('transfer', {'asset': asset, 'from': 'Funding', 'to': 'Unified Trading', 'amount': amount}, token, key)
    print('Ready:', email, '(password: UniversityDemo123!)', flush=True)
print('Each fresh account: Funding 999000 USDT / 99 BTC; Unified Trading 1000 USDT / 1 BTC.')
print('Repeated setup replays fixed keys; it does not replenish funds spent during the demonstration.')
