"""Capture the 4.5.1 settings example; synthetic state, no actual microphone."""
from test_preview451 import *
if __name__=='__main__':
 try:
  start()
  with tempfile.TemporaryDirectory() as d,sync_playwright() as p:
   c=context(p,pathlib.Path(d));t=c.pages[0];t.goto(URL);ready(t);mock(t);tap(t,'sim')
   t.locator('#voicePriority').select_option('voice');t.evaluate("panel.querySelector('.dialog-body').scrollTop=0");shot(t,'gps59451-voice-settings')
   t.evaluate("voiceAvailability='downloadable'");tap(t,'voiceCheck');wait(t,'!voicePrepare.hidden');shot(t,'gps59451-diagnosis')
   assert not errors and not external;c.close()
 finally:stop()
