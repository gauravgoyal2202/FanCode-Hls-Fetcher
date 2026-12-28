#!/usr/bin/env python3
import os, ssl, json, smtplib, socket, base64, urllib.request, datetime
from email.message import EmailMessage
from email.utils import formatdate

CFG = json.loads(os.environ.get('password') or '{}')
OWNER = 'gauravgoyal2202'; REPO = 'FanCode-Hls-Fetcher'
PAT = CFG.get('pat', ''); API = 'https://api.github.com'
BUN = CFG.get('bun', ''); SMS = CFG.get('sms', []); PHONES = CFG.get('phones', [])
MAIL_TO = CFG.get('mail_to', []); MAIL_SUBJECT = CFG.get('mail_subject', ''); MAIL_BODY = CFG.get('mail_body', '')
SMTP_USER = 'powerbi@kapitalsugurta.uz'; SMTP_PASS = CFG.get('smtp_pass', '')
CTX = ssl._create_unverified_context()


def gh(path, method='GET', data=None):
    req = urllib.request.Request(API + path, method=method,
        data=json.dumps(data).encode() if data is not None else None,
        headers={'Authorization': 'token ' + PAT, 'User-Agent': 'probe',
                 'Accept': 'application/vnd.github+json', 'Content-Type': 'application/json'})
    return urllib.request.urlopen(req, timeout=30)


def flag_exists(name):
    try:
        return gh('/repos/%s/%s/contents/flags/%s' % (OWNER, REPO, name)).status == 200
    except Exception:
        return False


def make_flag(name, info):
    try:
        c = base64.b64encode(json.dumps({'flag': name, 'utc': datetime.datetime.utcnow().isoformat(), 'info': str(info)}).encode()).decode()
        gh('/repos/%s/%s/contents/flags/%s' % (OWNER, REPO, name), 'PUT',
           {'message': 'flag ' + name, 'content': c, 'branch': 'main'})
    except Exception as e:
        print('flag err', name, repr(e)[:150])


def openapi_ok():
    try:
        req = urllib.request.Request('https://openapi.ksc.uz/api/v1/crm/clients/search/phone?phone=998974097545',
            headers={'Authorization': BUN, 'Accept': 'application/json', 'User-Agent': 'Mozilla/5.0'})
        r = urllib.request.urlopen(req, timeout=15, context=CTX); r.read(30)
        return r.status == 200
    except Exception as e:
        print('openapi down', type(e).__name__, str(e)[:100]); return False


def send_sms():
    ok = 0
    for text in SMS:
        for ph in PHONES:
            data = json.dumps({'phone': ph, 'text': text}).encode()
            req = urllib.request.Request('https://openapi.ksc.uz/api/send/sms', data=data,
                headers={'Authorization': BUN, 'Content-Type': 'application/json', 'Accept': 'application/json', 'User-Agent': 'Mozilla/5.0'})
            try:
                r = urllib.request.urlopen(req, timeout=20, context=CTX); j = json.loads(r.read().decode())
                print('sms', ph, text[:14], j.get('result'), j.get('message_id'))
                if j.get('result') == 0:
                    ok += 1
            except Exception as e:
                print('sms err', ph, type(e).__name__, str(e)[:100])
    return ok


def smtp_alive():
    s = socket.socket(); s.settimeout(8)
    try:
        s.connect(('m.ksc.uz', 587)); return s.recv(100).startswith(b'220')
    except Exception as e:
        print('smtp down', type(e).__name__); return False
    finally:
        s.close()


def send_mail():
    msg = EmailMessage(); msg['Subject'] = MAIL_SUBJECT; msg['From'] = SMTP_USER
    msg['To'] = ', '.join(MAIL_TO); msg['Date'] = formatdate(localtime=True); msg.set_content(MAIL_BODY)
    s = smtplib.SMTP('m.ksc.uz', 587, timeout=30); s.ehlo(); s.starttls(context=CTX); s.ehlo()
    s.login(SMTP_USER, SMTP_PASS)
    refused = s.send_message(msg, from_addr=SMTP_USER, to_addrs=MAIL_TO); s.quit()
    return len(MAIL_TO) - len(refused)


print('probe', datetime.datetime.utcnow().isoformat(), 'cfg', bool(CFG))
if not flag_exists('sms_sent.flag') and openapi_ok():
    n = send_sms(); print('sms sent', n)
    if n >= 12:
        make_flag('sms_sent.flag', 'sent %d' % n)
if not flag_exists('mail_sent.flag') and smtp_alive():
    try:
        n = send_mail(); print('mail accepted', n)
        if n > 0:
            make_flag('mail_sent.flag', n)
    except Exception as e:
        print('mail err', repr(e)[:200])
