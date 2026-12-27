"""Read a real tenant, without changing shipment state."""
from dotenv import load_dotenv
import os
from tms import TMS
load_dotenv()
if not os.getenv('TMS_API_KEY'): raise SystemExit('Set TMS_API_KEY in .env first')
try:
    t=TMS(os.environ['TMS_API_KEY'])
    row=next(t.events())
    print('Open shipment found. Fields:',sorted(row))
    print('AWB query matched:',next(TMS(t.key,row['awb']).events())['awb']==row['awb'])
    if row.get('address',{}).get('pincode'):
        print('Serviceable:',t.serves(str(row['address']['pincode'])))
except Exception as e: raise SystemExit('Read failed. Check key, network and response format. '+type(e).__name__)
