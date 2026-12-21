"""Payment provider boundary: only manual receipt requests are currently enabled.
Future provider webhooks must verify signature, provider transaction id and amount
server-side, then use the same atomic settlement path. No client-driven completion."""
from .core import Fault, receipt_data
class ManualProvider:
    code='manual'
    def validate_receipt(self,payload):return receipt_data(payload)
PROVIDERS={'manual':ManualProvider()}
def get_provider(code):
    if not isinstance(code,str) or code not in PROVIDERS:raise Fault('unsupported_provider')
    return PROVIDERS[code]
