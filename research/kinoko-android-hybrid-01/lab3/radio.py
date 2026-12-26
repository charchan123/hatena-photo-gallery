"""Disposable AVD only. No identifiers, SSID or network addresses in results."""
import re,time,subprocess
def attempt(sh,*args):
    try:return sh(*args)
    except subprocess.SubprocessError:return "unavailable"
def change(sh,emit,step,wifi,data,reconnect=False):
    attempt(sh,'svc','data','enable' if data else 'disable')
    attempt(sh,'cmd','wifi','set-wifi-enabled','enabled' if wifi else 'disabled')
    if step==0:attempt(sh,'svc','bluetooth','enable')
    if reconnect and wifi and step>0:
        time.sleep(3)
        # Documented emulator virtual access point on a fresh AVD only.
        attempt(sh,"cmd","wifi","connect-network","AndroidWifi","open")
    for _ in range(30 if reconnect else 8):
        time.sleep(1)
        dump=attempt(sh,'dumpsys','connectivity')
        match=re.search(r'Active default network:\s*(\d+|none|null)',dump,re.I)
        route="unknown"
        if match:
            uid=match.group(1)
            if not uid.isdigit():route="offline"
            else:
                line=next((l for l in dump.splitlines() if ("network{"+uid+"}" in l or "network="+uid+"," in l or "network="+uid+" " in l) and 'Transports:' in l),'')
                if 'Transports: WIFI' in line:route="wifi"
                if 'Transports: CELLULAR' in line:route="cell"
        if route==('wifi' if wifi else 'cell' if data else 'offline'):break
    bt=bool(re.search(r'state:\s*ON\b|enabled:\s*true',attempt(sh,'dumpsys','bluetooth_manager'),re.I))
    on=bool(re.search(r'wi-?fi is enabled',attempt(sh,'cmd','wifi','status'),re.I))
    emit("radio",span=step,wifi=wifi,data=data,route=route,bt=bt,enable=on,dark="mWakefulness=Asleep" in attempt(sh,'dumpsys','power'))
    return route
def reset(sh):
    attempt(sh,"svc","data","enable")
    attempt(sh,"cmd","wifi","set-wifi-enabled","enabled")
