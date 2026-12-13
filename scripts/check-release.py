"""Repeatable public-API acceptance check. Run only against the disposable teaching stack."""
import json
import os
import uuid
from decimal import Decimal as D
from urllib.request import Request, urlopen
from urllib.error import HTTPError

BASE = os.environ.get('BASE_URL', 'http://127.0.0.1:18085').rstrip('/')
rows = []

def call(path, body=None, token=None, key=None, expected=200):
    headers = {'Content-Type': 'application/json'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    if body is not None:
        headers['Idempotency-Key'] = key or str(uuid.uuid4())
    req = Request(BASE + '/api/' + path, data=None if body is None else json.dumps(body).encode(), headers=headers)
    try:
        with urlopen(req, timeout=30) as response:
            status, raw = response.status, response.read()
    except HTTPError as error:
        status, raw = error.code, error.read()
    data = json.loads(raw) if raw else None
    assert status == expected, (path, status, data)
    return data

def passed(fr, result):
    rows.append({'requirement': fr, 'result': result})
    print(fr + ': ' + result, flush=True)

def balances(token):
    return {(w['kind'], w['asset']): (D(w['available']), D(w['locked'])) for w in call('balances', token=token)}

def main():
    assert call('health')['status'] == 'ready'
    email = 'acceptance-' + uuid.uuid4().hex + '@example.com'
    password = 'UniversityAcceptance123!'
    account = call('auth/register', {'email': email, 'password': password, 'country': 'RS'})
    token = account['accessToken']
    call('auth/logout', {}, token)
    token = call('auth/login', {'email': email, 'password': password})['accessToken']
    call('auth/login', {'email': email, 'password': 'IncorrectPassword123!'}, expected=401)
    passed('FR-1 / US-1', 'registration, logout, login and invalid credentials checked')
    market = call('market?instrument=BTCUSDT')
    assert isinstance(market['bids'], list) and isinstance(market['asks'], list) and isinstance(market['trades'], list)
    passed('FR-2 / US-2', 'guest receives aggregate order book and trade list')
    call('balances', expected=401)
    assert len(balances(token)) == 4 and all(v == (0, 0) for v in balances(token).values())
    passed('FR-3 / US-3', 'four zero wallets for new user; unauthenticated request rejected')
    call('faucet', {}, token)
    before = balances(token)
    request = {'asset': 'USDT', 'from': 'Funding', 'to': 'Unified Trading', 'amount': '25.00000000'}
    key = str(uuid.uuid4())
    first = call('transfer', request, token, key)
    assert first['message'] == 'Transfer completed.'
    uuid.UUID(first['reference'])
    after = balances(token)
    assert after[('Funding', 'USDT')][0] == before[('Funding', 'USDT')][0] - 25
    assert after[('Unified Trading', 'USDT')][0] == 25
    assert call('transfer', request, token, key) == first and balances(token) == after
    error = call('transfer', {**request, 'amount': '1000001'}, token, expected=400)
    assert error['error'] == 'Insufficient available USDT in Funding.' and balances(token) == after
    passed('FR-4 / US-4', '25 USDT transfer, exact replay and rejected overdraft preserve expected balances')
    # A deliberately low limit price avoids crossing normal demonstration orders.
    order = call('orders', {'side': 'Buy', 'type': 'Limit', 'quantity': '0.001000', 'price': '1.00', 'instrument': 'BTCUSDT'}, token)
    assert order['status'] == 'Open' and D(order['remaining']) == D('.001')
    assert balances(token)[('Unified Trading', 'USDT')][1] == D('.001')
    call('orders', {'side': 'Buy', 'type': 'Limit', 'quantity': '0', 'price': '1', 'instrument': 'BTCUSDT'}, token, expected=400)
    passed('FR-5 / US-5', 'limit order Open with reserve .001 USDT; zero quantity rejected')
    call('orders/' + order['id'] + '/cancel', {}, token)
    assert balances(token) == after
    passed('FR-6 / US-6', 'cancel releases full reserve')
    maker = call('auth/register', {'email': 'maker-' + uuid.uuid4().hex + '@example.com', 'password': password, 'country': 'RS'})['accessToken']
    call('faucet', {}, maker)
    call('transfer', {'asset': 'BTC', 'from': 'Funding', 'to': 'Unified Trading', 'amount': '.001'}, maker)
    call('transfer', {**request, 'amount': '75'}, token)
    sell = call('orders', {'side': 'Sell', 'type': 'Limit', 'quantity': '.001', 'price': '50000', 'instrument': 'BTCUSDT'}, maker)
    assert sell['status'] == 'Open'
    bought = call('orders', {'side': 'Buy', 'type': 'Market', 'quantity': '.001', 'instrument': 'BTCUSDT'}, token)
    assert bought['status'] == 'Filled' and D(bought['remaining']) == 0
    assert call('market?instrument=BTCUSDT')['trades'], 'real match must appear in public trades'
    error = call('orders', {'side': 'Buy', 'type': 'Market', 'quantity': '.001', 'instrument': 'BTCUSDT'}, token, expected=400)
    assert error['error'] == 'No liquidity is available for this market order.'
    print('FR-5 additional: real counterparty market fill and empty-book rejection passed', flush=True)
    ledger = call('ledger', token=token)
    assert len(ledger) <= 100
    assert [int(x['id']) for x in ledger] == sorted([int(x['id']) for x in ledger], reverse=True)
    assert all(D(x['availableDelta']) + D(x['lockedDelta']) != 0 for x in ledger)
    assert len([x for x in ledger if x['referenceId'] == first['reference']]) == 2
    passed('FR-7 / US-7', 'descending ledger, two transfer entries, reserve-only entries hidden')
    initial = balances(token)
    deposit = call('liquidity-deposit', {'btc': '0', 'usdt': '100', 'sourceAccount': 'Funding'}, token)
    assert deposit['status'] == 'Pending' and deposit['sourceAccount'] == 'Funding'
    assert balances(token)[('Funding', 'USDT')][0] == initial[('Funding', 'USDT')][0] - 100
    call('liquidity-cancel', {'id': deposit['id']}, token)
    assert balances(token) == initial
    error = call('liquidity-deposit', {'btc': '0', 'usdt': '0', 'sourceAccount': 'Funding'}, token, expected=400)
    assert error['error'] == 'Enter a positive contribution in either asset.' and balances(token) == initial
    passed('FR-8 / US-8', 'Funding deposit Pending, cancellation refunds 100 USDT; zero contribution rejected')
    print(json.dumps({'passed': len(rows), 'checks': rows}, indent=2))

if __name__ == '__main__':
    main()
