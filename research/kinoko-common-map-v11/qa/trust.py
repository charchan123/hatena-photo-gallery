"""Isolated feasibility check. Ephemeral keys and artificial clock, never shipped in app."""
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.exceptions import InvalidSignature
import json,hashlib
def wire(m):return json.dumps(m,sort_keys=True,separators=(',',':'),allow_nan=False).encode('ascii')
def verify(row,sig,content,keyring,revoked,now,due,highest):
 if row['kid'] not in keyring or row['kid'] in revoked or now>=due:return False
 try:keyring[row['kid']].verify(sig,wire(row))
 except InvalidSignature:return False
 return (row['issuer']=='demo' and row['target']=='studio-test' and row['id']=='test' and row['kind']=='public-base'
         and row['version']>highest and row['issued']<=now<row['expires']
         and len(content)==row['bytes'] and hashlib.sha256(content).hexdigest()==row['digest'])
key=Ed25519PrivateKey.generate();second=Ed25519PrivateKey.generate()
def trial(change={},bad=False,revoke=False,time=5,due=8,data=b'synthetic',signer=key):
 row=dict(kid='demo01',issuer='demo',kind='public-base',target='studio-test',version=2,id='test',issued=3,expires=7,bytes=9,digest=hashlib.sha256(b'synthetic').hexdigest(),region='synthetic',crs='EPSG:3857',layers=['sample'],credits='synthetic',dem='fixture')|change
 sig=signer.sign(wire(row));return verify(row,sig,data,{'demo01':key.public_key()},{'demo01'} if revoke else set(),time,due,1)
assert trial()
for name,test in {'unknown-key':trial({'kid':'x'}),'wrong-key':trial(signer=second),'revoked':trial(revoke=True),'expired':trial(time=7),'future':trial(time=2),'stale-list':trial(due=5),'rollback':trial({'version':1}),'other-issuer':trial({'issuer':'other'}),'different':trial(data=b'synthetiC'),'short':trial(data=b'a')}.items():
 assert not test,name
print('demo signature only, valid 1, policy rejects 10. No key exported.')
