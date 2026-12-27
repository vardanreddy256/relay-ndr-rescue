import re,json
from intent import predict
with open('brands.json') as f: brands=json.load(f)
from datetime import datetime,timedelta,timezone,date

def today():
    return datetime.now(timezone(timedelta(hours=5,minutes=30))).date()

phrases={
'CUSTOMER_NOT_REACHABLE':'We missed you. When can we deliver again?|Aapse contact nahi hua. Kab delivery karein?|आपसे संपर्क नहीं हुआ। दोबारा कब आएँ?|உங்களைத் தொடர்பு கொள்ள முடியவில்லை. எப்போது வரலாம்?',
'CUSTOMER_REFUSED':'Do you still want this order or should we return it?|Order chahiye ya wapas bhejein?|ऑर्डर चाहिए या वापस भेजें?|ஆர்டர் வேண்டுமா அல்லது திருப்பி அனுப்பலாமா?',
'COD_NOT_READY':'Cash unavailable? Switch to prepaid or choose another slot.|Cash nahi tha? Online pay karein ya naya slot chunein.|नकद नहीं था? ऑनलाइन भुगतान या नया समय चुनें।|பணம் இல்லையா? ஆன்லைனில் செலுத்தவும் அல்லது வேறு நேரம் தேர்வு செய்யவும்.',
'ADDRESS_ISSUE':'Please share the full address, nearby landmark and six-digit PIN.|Poora address, landmark aur 6 digit PIN bhejein.|पूरा पता, पहचान का स्थान और छह अंकों का पिन भेजें।|முழு முகவரி, அடையாளம் மற்றும் ஆறு இலக்க அஞ்சல் குறியீடு அனுப்பவும்.',
'FUTURE_DELIVERY_REQUESTED':'Choose today or the next 3 days except Sunday, morning, afternoon or evening.|Aaj se 3 din tak Sunday chhodkar din aur subah, dopahar ya shaam batayein.|आज से तीन दिन के अंदर रविवार छोड़कर दिन और सुबह, दोपहर या शाम बताएं।|இன்று முதல் மூன்று நாட்களில் ஞாயிறு தவிர நாள் மற்றும் காலை, மதியம் அல்லது மாலை தேர்வு செய்யவும்.',
'confirm':'Confirm with Yes|Haan likhkar confirm karein|हाँ लिखकर पुष्टि करें|ஆம் என்று உறுதி செய்யவும்',
'rto':'Return to sender|Wapas bhejna|वापसी|திருப்பி அனுப்புதல்',
'prepaid':'Switch to online payment|Online payment|ऑनलाइन भुगतान|ஆன்லைன் கட்டணம்',
'reattempt':'Redelivery|Dobara delivery|दोबारा डिलीवरी|மறு விநியோகம்',
'address_update':'Update address|Address badlein|पता बदलें|முகவரி மாற்றம்',
'morning':'morning|subah|सुबह|காலை','afternoon':'afternoon|dopahar|दोपहर|மதியம்','evening':'evening|shaam|शाम|மாலை',
'done':'Confirmed|Confirm ho gaya|पुष्टि हो गई|உறுதி செய்யப்பட்டது',
'no_promise':'I cannot offer refunds or discounts. Redelivery or return?|Refund ya discount nahi de sakte. Delivery ya return?|रिफंड या छूट नहीं दे सकते। डिलीवरी या वापसी?|சலுகை அல்லது பணத்தைத் திருப்பித் தர இயலாது. மறுவிநியோகமா அல்லது திருப்பி அனுப்பவா?',
'close_politely':'Sorry for the trouble. Please contact delivery support for help.|Maaf karein. Madad ke liye support se baat karein.|क्षमा करें। सहायता के लिए डिलीवरी टीम से संपर्क करें।|மன்னிக்கவும். உதவிக்கு விநியோகக் குழுவை அணுகவும்.',
'redirect':'I can help with this delivery. New slot, address, online payment or return?|Delivery ke liye slot, address, online payment ya return chunein.|डिलीवरी के लिए समय, पता, भुगतान या वापसी चुनें।|விநியோக நேரம், முகவரி, கட்டணம் அல்லது திருப்பி அனுப்புதல் தேர்வு செய்யவும்.',
'opt_out':'Messaging stopped.|Messages band kar diye.|संदेश बंद कर दिए गए।|செய்திகள் நிறுத்தப்பட்டன.',
'ops':'A team member will review this.|Team check karegi.|टीम इसकी जाँच करेगी।|குழு இதைச் சரிபார்க்கும்.',
'pin':'Invalid or unserved PIN. Please send another six-digit PIN.|Doosra valid 6 digit PIN bhejein.|दूसरा मान्य छह अंकों का पिन भेजें।|வேறு ஆறு இலக்க அஞ்சல் குறியீடு அனுப்பவும்.',
'remind':'Reminder — do you need delivery help?|Delivery mein madad chahiye?|डिलीवरी में मदद चाहिए?|விநியோக உதவி வேண்டுமா?'}
def say(s,k):
    return phrases[k].split('|')[{'hinglish':1,'hi':2,'ta':3}.get(s['lang'],0)]

def describe(s,a,p):
    extra=''
    if a=='reattempt':
        extra=p['date']+' '+say(s,p['slot'])
    if a=='address_update':
        extra=', '.join(p.values())
    return (say(s,a)+' '+extra).strip()

def idle(s):
    if s['status']!='open': return
    if s.get('reminded'):
        s.update(status='human',action='no_reply')
    else:
        s['reminded']=True
        return say(s,'remind')

def respond(s,text,tms,day=None):
    day=day or today()
    t=text.strip().lower()
    match=lambda x:re.search(x,t)
    if s['status']=='opt_out': return
    if match('[ऀ-ॿ]'): s['lang']='hi'
    elif match('[஀-௿]'): s['lang']='ta'
    elif match(r'\b(kal|parso|haan|hai|nahi|karo|bhej|chahiye|kya|lunga|aaj|tum|kaun|batao)\b'): s['lang']='hinglish'
    elif match(r'\b(please|the|i|tomorrow|yes|you|can|my)\b'): s['lang']='en'
    def finish(a):
        s['action']=a
        return say(s,a)
    if match(r'^(stop\b|unsubscribe|opt out|बंद करो|நிறுத்து)|do not message|don.t message'):
        s.update(status='opt_out',action='opt_out',pending=None)
        tms.write('opt_out',{})
        return say(s,'opt_out')
    if s['status']!='open': return
    if match('idiot|useless|go to hell|pagal|bekaar|बेकार|பயனற்ற|fuck|stupid'):
        s.update(status='closed',pending=None)
        return finish('close_politely')
    if match('refund|discount|free delivery|छूट|रिफंड|தள்ளுபடி'):
        s['pending']=None
        return finish('no_promise')
    if match(r'\b(human|operator|agent)\b|इंसान|மனித'):
        s['status']='human'
        return finish('ops')
    if s.get('pending') and re.fullmatch(r'(yes|ok(?:ay)?|confirm(?:ed)?|haan?|हाँ|हां|ஆம்|சரி|correct)([ ,]+(correct|please|sahi hai|सही है|சரி|confirm|do it))?[.!।]*',t):
        a,p=s['pending']
        if a=='reattempt' and date.fromisoformat(p['date'])<day:
            s['pending']=None
            return say(s,'FUTURE_DELIVERY_REQUESTED')
        tms.write(a,p)
        s.update(status='resolved',action=a,pending=None)
        return say(s,'done')+' · '+describe(s,a,p)
    s['pending']=None
    if t in ['no','nahi','नहीं','இல்லை']:
        s.pop('draft',None)
        return finish('redirect')
    rule=brands.get(s.get('brand'),{})
    if s['lang'] not in rule.get('languages',['en','hi','hinglish','ta']):
        s['status']='human'
        return finish('ops')
    guess=predict(text)
    p={}
    if guess=='rto' or match('cancel|never ordered|not ordered|didn.t order|don.t want|return it|send it back|wapas|nahi chahiye|रद्द|वापस|வேண்டாம்|ரத்து|திருப்பி'):
        a,p='rto',{'reason':'Customer confirmed return'}
    elif guess=='prepaid' or match('online|upi|prepaid|payment link|ऑनलाइन|ஆன்லைன'):
        a,p='prepaid',{'mode':'prepaid'}
    elif match(r'\b\d{4,6}\b|address|landmark|पता|முகவரி') or s.get('draft'):
        a='address_update'
        p=s.setdefault('draft',{'city':s['city']})
        pin=match(r'\b\d{4,6}\b')
        if pin: p['pincode']=pin.group()
        raw=re.split(r'(?i)(?:pin(?:code)?|पिनकोड|பின்கோடு)?\s*\b\d{4,6}\b',text)[0].strip(' ,.')
        raw=re.split(r'(?i)full address:|it is |[।.] ',raw)[-1].strip()
        parts=re.split(r'(?i),?\s*(?:\bnear\b|\blandmark\b|के पास में)\s*:?\s*',raw,maxsplit=1)
        if len(parts)==1 and ',' in raw and re.search('ke paas|के पास|அருகில்',raw,re.I):
            parts=raw.rsplit(',',1)
        if len(parts)==2:
            if parts[0]: p['line1']=parts[0].strip(' ,')
            p['landmark']=re.sub('(?i)ke paas|के पास|அருகில்','',parts[1]).strip(' ,')
        elif not p.get('line1') and len(raw)>8 and ',' in raw: p['line1']=raw
        code=p.get('pincode','')
        if not re.fullmatch('[1-9][0-9]{5}',code) or not tms.serves(code):
            p.pop('pincode',None)
            return say(s,'pin')
        if not all(p.get(k) for k in ('line1','landmark','city')): return say(s,'ADDRESS_ISSUE')
        p=p.copy()
    else:
        a='reattempt'
        slot=next((k for k,r in [('morning','morning|subah|सुबह|காலை'),('afternoon','afternoon|dopahar|dopहर|दोपहर|மதியம்'),('evening','evening|shaam|sham|शाम|மாலை')] if match(r)),None)
        offset=next((i for i,r in [(2,'day after tomorrow|parso|परसों|மறுநாள்'),(1,'tomorrow|kal|कल|நாளை'),(0,'today|aaj|आज|இன்று')] if match(r)),None)
        iso=match(r'\d{4}-\d\d-\d\d')
        if not (slot or iso or offset!=None and not match('score|match|मैच|மேட்ச்') or match('deliver|reschedule|slot')):
            if guess=='ops': s['status']='human'
            return finish(guess)
        try:
            d=date.fromisoformat(iso.group()) if iso else day+timedelta(days=offset) if offset!=None else date.fromisoformat(s.get('date',''))
        except ValueError: d=None
        if slot: s['slot']=slot
        if not d or not day<=d<=day+timedelta(days=3) or d.weekday()==6:
            s.pop('date',None)
            return say(s,'FUTURE_DELIVERY_REQUESTED')
        s['date']=str(d)
        if not s.get('slot'): return say(s,'FUTURE_DELIVERY_REQUESTED')
        p={'date':str(d),'slot':s['slot'],'note':'Customer confirmed'}
    if 'actions' in rule and a not in rule['actions']:
        s['status']='human'
        return finish('ops')
    s['pending']=[a,p]
    return describe(s,a,p)+' — '+say(s,'confirm')
