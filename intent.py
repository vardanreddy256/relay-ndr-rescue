"""Small nearest-neighbour intent classifier for paraphrases outside explicit rules."""
import re
examples={
    'prepaid':['please send a payment request','can i pay digitally','can i pay by card','link bhej do payment ke liye'],
    'rto':['please take it back','i do not need this parcel','i no longer need the package','parcel wapas bhej dena'],
    'ops':['connect me to support','can someone call me','speak to a person'],
    'FUTURE_DELIVERY_REQUESTED':['come another day','try again later','i missed the courier']
}
def features(text):
    clean=' '+re.sub(r'[^a-z ]','',text.lower())+' '
    return {clean[i:i+3] for i in range(len(clean)-2)}
training=[(features(x),k) for k,v in examples.items() for x in v]
def predict(text):
    f=features(text)
    confidence,label=max((len(f & x)/len(f | x),k) for x,k in training)
    return label if confidence>=.62 else 'redirect'
