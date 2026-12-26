"""Disposable AVD only. Read the effective transport, never persist names, addresses or network IDs."""
import re,time,subprocess
def change(sh,emit,step,wifi,data):
    def enabled(value):return 'enable' if value else 'disable'
    try:
        sh('svc','data',enabled(data))
        sh('svc','wifi',enabled(wifi))
        if step==0:sh('svc','bluetooth','enable')
        for _ in range(7):
            time.sleep(1)
            dump=sh('dumpsys','connectivity')
            match=re.search(r'Active default network:\s*(\d+|none|null)',dump,re.I)
            route="unknown"
            if match:
                uid=match.group(1)
                if not uid.isdigit():route="offline"
                else:
                    line=next((l for l in dump.splitlines() if "network{"+uid+"}" in l and 'Transports:' in l),'')
                    if 'Transports: WIFI' in line:route="wifi"
                    if 'Transports: CELLULAR' in line:route="cell"
            if route==('wifi' if wifi else 'cell' if data else 'offline'):break
        bt=bool(re.search(r'state:\s*ON\b|enabled:\s*true',sh('dumpsys','bluetooth_manager'),re.I))
        emit("radio",span=step,wifi=wifi,data=data,route=route,bt=bt,dark="mWakefulness=Asleep" in sh('dumpsys','power'))
    except subprocess.SubprocessError:emit("radio",span=step,route="unavailable")
def reset(sh):
    sh("svc","data","enable")
    sh("svc","wifi","enable")
