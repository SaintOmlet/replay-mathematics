"""Independent browser-side ALTCHA v1 solver for disposable test requests."""
import base64
import hashlib
import json


def solve(challenge):
    for number in range(challenge['maxNumber'] + 1):
        if hashlib.sha256((challenge['salt'] + str(number)).encode('ascii')).hexdigest() == challenge['challenge']:
            payload = {key: challenge[key] for key in ('algorithm', 'challenge', 'salt', 'signature')}
            payload['number'] = number
            return base64.b64encode(json.dumps(payload).encode()).decode('ascii')
    raise AssertionError('No ALTCHA solution within declared work bound')
