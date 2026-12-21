"""Strict matching and ordinary freight policy, independent from UI or AI."""
from datetime import date,datetime,timedelta,timezone
from math import radians,sin,cos,asin,sqrt
from uuid import UUID
import re
from ati_client import *

def firm_rejection(firm,blocked):
    f=asdict(firm);ati=str(f.get('ati_id') or '')
    if not ati or blocked is None:return 'firm_missing'
    if ati in blocked:return 'blacklist'
    r=number(f.get('score'));cl=number(f.get('claims_count'));lite=number(f.get('leveled_claims_count'))
    if r is None or r<=4.5:return 'rating'
    if cl is None or lite is None:return 'firm_missing'
    if cl!=0 or lite!=0:return 'claims'
    if (number(f.get('negative_points_sum')) or 0)!=0 or f.get('deletion_date'):return 'risk'
    verified=any((number(f.get(k)) or 0)>0 for k in ('position_in_city','position_in_country')) or (number(asdict(f.get('passport')).get('ati_data_match_point')) or 0)>0
    if not verified:return 'unverified'
    return ''
def safe_firm(firm,blocked):
    return not firm_rejection(firm,blocked)

def cargo_parts(r):
    route=asdict(r.get('route'));loading=asdict(route.get('loading'))
    points=[loading]+[x for x in aslist(route.get('way_points')) if isinstance(x,dict) and x.get('type')=='loading']
    parts=[];seen=set()
    for p in points:
        for c in aslist(p.get('cargos')):
            if not isinstance(c,dict):continue
            i=c.get('cargo_id')
            if i is not None and i in seen:continue
            if i is not None:seen.add(i)
            parts.append(c)
    return parts

def cargo_rejection(r):
    if not isinstance(r,dict) or not r.get('cargo_id'):return 'incomplete'
    route=asdict(r.get('route'));loading=asdict(route.get('loading'));dates=asdict(loading.get('dates'));payment=asdict(r.get('payment'))
    if dates.get('type')=='rate-request' or payment.get('type')=='rate-request':return 'rate_request'
    if not fresh_date(dates):return 'expired'
    if (number(asdict(r.get('truck')).get('adr')) or 0)>0:return 'restricted'
    desc=' '.join(str(c.get('name') or '') for c in cargo_parts(r))+' '+str(r.get('note') or '')
    if classify(desc)=='special':return 'restricted'
    if not (ident(loading.get('city_id')) and ident(asdict(route.get('unloading')).get('city_id'))):return 'incomplete'
    return ''
def cargo_candidate(r):return not cargo_rejection(r)
def total_quantity(parts,key):
    vals=[]
    for p in parts:
        w=asdict(p.get(key));n=number(w.get('quantity'))
        if n is None:return None
        if key=='weight':
            if w.get('type')=='kilos':n/=1000
            elif w.get('type')!='tons':return None
        vals.append(n)
    return sum(vals) if vals else None
def fit_route(a,b):
    return a.get('country') in CIS|{'RU'} and b.get('country') in CIS|{'RU'} and a.get('country')!=b.get('country')
def date_range(first,last):
    a=parse_day(first);b=parse_day(last)
    return (a.isoformat() if a else '',b.isoformat() if b else '')
def contact_ids(r):
    ids=[]
    for x in aslist(r.get('contacts')):
        if isinstance(x,int) and x>=0 and x not in ids:ids.append(x)
    return ids[:5]
def cargo_card_url(value):
    """ATI web card uses the top-level cargo UUID, never a nested cargo ID.
    Restrict the generated link to ATI's loadinfo path; never attach credentials.
    """
    if not isinstance(value,str) or not re.fullmatch(r'[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}',value):
        return ''
    return 'https://loads.ati.su/loadinfo/'+str(UUID(value))

def normalize_cargo(r,cat,firm):
    route=asdict(r.get('route'));l=asdict(route.get('loading'));u=asdict(route.get('unloading'))
    a,b=cat.city(l.get('city_id')),cat.city(u.get('city_id'))
    if not (a['name'] and b['name'] and a['country'] and b['country']):return None
    truck=asdict(r.get('truck'));payment=asdict(r.get('payment'));parts=cargo_parts(r)
    ids=[]
    for i in aslist(truck.get('body_types')):
        if isinstance(i,int) and i not in ids:ids.append(i)
    weight=total_quantity(parts,'weight');required=number(truck.get('required_capacity'))
    min_weight=max(x for x in [weight,required] if x is not None) if weight is not None or required is not None else None
    dates=asdict(l.get('dates'));a_date,b_date=date_range(dates.get('first_date'),dates.get('last_date'))
    if not a_date and dates.get('type')=='ready':a_date=date.today().isoformat()
    rates=[];rate_options=[]
    currency_id=payment.get('currency_type');cur=cat.currency(currency_id)
    for key,label in [('rate_without_vat','QQSsiz'),('rate_with_vat','QQS bilan'),('cash','Naqd')]:
        val=number(payment.get(key))
        if val is not None and val>0:
            rates.append(f'{val:g} {cur} · {label}');rate_options.append({'amount':val,'label':label})
    return {'id':str(r['cargo_id']),'card_url':cargo_card_url(r['cargo_id']),'cargo_number':str(r.get('cargo_number') or ''),'kind':'cargo','origin':a,'dest':b,'body_ids':ids,'bodies':cat.body_names(ids),'cargo':', '.join(dict.fromkeys(str(c.get('name') or '') for c in parts if c.get('name'))) or 'Nomi ko‘rsatilmagan',
            'weight':weight,'min_weight':min_weight,'volume':total_quantity(parts,'volume'),'date_from':a_date,'date_to':b_date,'date':date_text(dates),
            'rate':' / '.join(rates),'rate_options':rate_options,'rate_currency':cur,'rate_currency_id':currency_id,'firm':firm.get('firm_name') or firm.get('full_name') or str(r.get('ati_id')),'score':firm.get('score'),'ati_id':str(r.get('ati_id') or ''),
            'claims':0,'contact':'; '.join(x for x in (names_of_contact(c) for c in aslist(r.get('contacts'))) if x),'contact_ids':contact_ids(r),'updated':str(r.get('updated_at') or r.get('added_at') or ''),'note':str(r.get('note') or '')[:2000],
            'trucks_count':truck.get('trucks_count'),'date_kind':dates.get('type'),'added':str(r.get('added_at') or ''),
            'distance':number(r.get('distance')),'load_type':truck.get('load_type'),'loading_ids':aslist(asdict(truck.get('body_loading')).get('types')),
            'round_trip':route.get('is_round_trip') is True,'team_driving':asdict(truck.get('requirements')).get('team_driving') is True,
            'direct':payment.get('direct_offer') is True,'prepayment':number(asdict(payment.get('prepayment')).get('percent')),
            'cash':number(payment.get('cash')),'vat':number(payment.get('rate_with_vat')),'no_vat':number(payment.get('rate_without_vat')),
            'payment_type':payment.get('type'),'payment_mode':asdict(payment.get('payment_mode')).get('type'),'payment_delay_days':number(asdict(payment.get('payment_mode')).get('payment_delay_days')),'prepayment_fuel':asdict(payment.get('prepayment')).get('using_fuel') is True,'temp_from':number(asdict(truck.get('temperature')).get('from')),'temp_to':number(asdict(truck.get('temperature')).get('to')),
            'length':max((v for p in parts if (v:=number(asdict(asdict(p.get('sizes')).get('length')).get('value'))) is not None),default=None),
            'width':max((v for p in parts if (v:=number(asdict(asdict(p.get('sizes')).get('width')).get('value'))) is not None),default=None),
            'height':max((v for p in parts if (v:=number(asdict(asdict(p.get('sizes')).get('height')).get('value'))) is not None),default=None),
            'demo':False,'source':'ATI.SU · yopiq maydonchalar'}
def cargo_scope(row,scope):
    a,b=row['origin'],row['dest'];ca,cb=a.get('country'),b.get('country')
    if scope=='all':return bool(ca and cb)
    if scope=='regional':return ca in CIS|{'RU'} and cb in CIS|{'RU'}
    if scope=='uz':return cb=='UZ'
    if scope=='ru':return ca=='RU' and cb in CIS
    return fit_route(a,b)
def km_between(a,b):
    coords=[number(x.get(k)) for x in (a,b) for k in ('lat','lon')]
    if any(x is None for x in coords):return None
    lat1,lon1,lat2,lon2=coords
    if abs(lat1)>90 or abs(lat2)>90 or abs(lon1)>180 or abs(lon2)>180:return None
    da,db=radians(lat2-lat1),radians(lon2-lon1)
    z=sin(da/2)**2+cos(radians(lat1))*cos(radians(lat2))*sin(db/2)**2
    return 6371*2*asin(sqrt(min(1,max(0,z))))
def local_load_filter(row,q,cat):
    if not row or not cargo_scope(row,q.get('scope','cis')):return False
    for key in ('origin','dest'):
        v=str(q.get(key,'')).strip();city=row[key];center=asdict(q.get(key+'_center'))
        if q.get(key+'_radius') not in (None,''):
            radius=number(q.get(key+'_radius'))
            d=km_between(center,city)
            if radius is None or radius<0 or d is None or d>radius:return False
        elif v:
            # Chosen geography takes precedence: exact city, region or country.
            # An unselected text query is exact-name/alias only, never substring.
            if ident(center.get('id')) and center.get('type') in (0,1,2):
                field={0:'country_id',1:'region_id',2:'id'}[center['type']]
                if ident(city.get(field))!=ident(center['id']):return False
            else:
                query=place_key(location_query(v))
                if not query or query not in {place_key(city.get(k,'')) for k in ('name','region','country_name')}:return False
    wanted=aslist(q.get('body_ids'))
    if q.get('body_id') not in (None,''):wanted=wanted+[q['body_id']]
    if wanted:
        try:wanted={int(i) for i in wanted}
        except (ValueError,TypeError):return False
        if not wanted.intersection(row.get('body_ids',[])):
            try:
                mask=cat.mask(list(wanted));row_mask=0
                for i in row['body_ids']:
                    if i in cat.bodies:row_mask|=cat.bodies[i]['mask']
                if not mask&row_mask:return False
            except ATIError:return False
    verified_keyword=norm(q.get('verified_keyword','')).strip()
    if verified_keyword and not any(verified_keyword in norm(row.get(k,'')) for k in ('cargo','firm','ati_id')):return False
    keyword=norm(q.get('keyword','')).strip()
    if keyword and keyword not in norm(row.get('cargo','')):return False
    for f in ('weight','volume','distance','length','width','height'):
        lower=number(q.get(f+'_min'));upper=number(q.get(f+'_max'));value=number(row.get(f))
        if (lower is not None and (value is None or value<lower)) or (upper is not None and (value is None or value>upper)):return False
    if q.get('date_from') or q.get('date_to'):
        lo=parse_day(q.get('date_from'));hi=parse_day(q.get('date_to'))
        a=parse_day(row.get('date_from'));b=parse_day(row.get('date_to')) or a
        if row.get('date_kind')!='permanent' and ((lo and (b is None or b<lo)) or (hi and (a is None or a>hi))):return False
    if q.get('loading_id') not in (None,''):
        try:
            if int(q['loading_id']) not in row.get('loading_ids',[]):return False
        except (TypeError,ValueError):return False
    if q.get('load_type') and row.get('load_type')!=q['load_type']:return False
    pay=q.get('payment')
    if pay=='advance' and (number(row.get('prepayment')) or 0)<=0:return False
    if pay in ('cash','vat','no_vat') and (number(row.get(pay)) or 0)<=0:return False
    if pay=='fixed' and not row.get('rate'):return False
    if pay=='no_bargain' and row.get('payment_type')!='without-bargaining':return False
    if q.get('direct') and not row.get('direct'):return False
    if q.get('round_trip') and not row.get('round_trip'):return False
    if q.get('hide_permanent') and row.get('date_kind')=='permanent':return False
    if q.get('hide_team') and row.get('team_driving'):return False
    hours=number(q.get('recent_hours'))
    if hours and hours>0:
        try:
            added=datetime.fromisoformat(str(row.get('added','')).replace('Z','+00:00'))
            if added.tzinfo is None:added=added.replace(tzinfo=timezone.utc)
            if added<datetime.now(timezone.utc)-timedelta(hours=hours):return False
        except (ValueError,TypeError):return False
    company=str(q.get('company','')).strip().casefold()
    if company and company not in str(row.get('firm','')).casefold() and company!=str(row.get('ati_id','')):return False
    return True
def truck_query(q,cat):
    # User picks ATI city IDs or receives them from selected cargo. No guessing.
    a=ident(q.get('from_id'));b=ident(q.get('to_id'))
    ta=q.get('from_type',2);tb=q.get('to_type',2)
    if not a or not b or ta not in (0,1,2) or tb not in (0,1,2):raise ATIError('validation','Jo‘nash va manzilni ATI ro‘yxatidan tanlang.')
    cat.resolve_geo([(ta,a),(tb,b)]);ca,cb=cat.geo(ta,a),cat.geo(tb,b)
    if not (ca.get('name') and ca.get('country') and cb.get('name') and cb.get('country')):raise ATIError('validation','ATI lug‘atidan aniq manzillarni tanlang.')
    ids=q.get('body_ids',[])
    if not isinstance(ids,list):raise ATIError('validation','Kuzov filtri noto‘g‘ri.')
    try:ids=[int(i) for i in ids]
    except (TypeError,ValueError):raise ATIError('validation','Kuzovni tanlang.') from None
    f={'from':{'type':ta,'id':a,'exact_only':ta==2},'to':{'type':tb,'id':b,'exact_only':tb==2}}
    if ids:cat.load_bodies();f['truck_type']=cat.mask(ids)
    for field,arg in [('weight','min_weight'),('volume','min_volume')]:
        raw=q.get(arg)
        if raw not in (None,''):
            v=number(raw)
            if v is None or v<=0 or v>9999:raise ATIError('validation',f'{field} qiymati noto‘g‘ri.')
            f[field]={'min':v}
    start=parse_day(q.get('date_from'));end=parse_day(q.get('date_to')) or start
    if q.get('date_from') and not start or q.get('date_to') and not parse_day(q['date_to']):raise ATIError('validation','Sanani to‘g‘ri kiriting.')
    if start and end and end<start:raise ATIError('validation','Sana oralig‘i noto‘g‘ri.')
    if end and not start:raise ATIError('validation','Boshlanish sanasini kiriting.')
    f['dates']={'date_option':'manual','date_from':start.isoformat()+'T00:00:00Z','date_to':end.isoformat()+'T00:00:00Z'} if start else {'date_option':'today-plus'}
    page=int(q.get('page',1))
    if not 1<=page<=100:raise ATIError('validation','Sahifa 1–100 oralig‘ida.')
    return {'page':page,'items_per_page':50,'filter':f},ca,cb
def geo_matches(g,wanted_type,wanted_id):
    if wanted_type==2:return g.get('type')==2 and g.get('id')==wanted_id
    if wanted_type==1:return g.get('region_id')==wanted_id
    return g.get('country_id')==wanted_id
def matching_dest(raw,q,cat):
    for x in aslist(raw.get('unloading_list')):
        x=asdict(x);t=x.get('point_type');i=ident(x.get('point_id'))
        if x.get('visible') is False or t not in (0,1,2) or not i:continue
        g=cat.geo(t,i)
        if geo_matches(g,q.get('to_type',2),ident(q.get('to_id'))):return g
    return {}
def truck_matches(raw,q,cat):
    a=cat.city(asdict(raw.get('loading')).get('city_id'))
    if not geo_matches(a,q.get('from_type',2),ident(q.get('from_id'))):return False
    if not matching_dest(raw,q,cat):return False
    trans=asdict(raw.get('transport'))
    for k,arg in [('weight','min_weight'),('volume','min_volume')]:
        v=number(q.get(arg));capacity=number(trans.get(k))
        if v is not None and (capacity is None or capacity<v):return False
    wanted=q.get('body_ids',[])
    if wanted:
        try:
            if not cat.mask([int(trans['car_type'])])&cat.mask([int(i) for i in wanted]):return False
        except (KeyError,ValueError,ATIError):return False
    first=parse_day(raw.get('first_date'));last=parse_day(raw.get('last_date'))
    if last is None or last<date.today():return False
    start=parse_day(q.get('date_from'));end=parse_day(q.get('date_to')) or start
    if start and (last<start or first is None or (end and first>end)):return False
    # Dangerous goods only offers are not operationally matched.
    if classify(str(raw.get('note') or ''))=='special':return False
    return True
def normalize_truck(r,cat,firm,account,q,demo):
    trans=asdict(r.get('transport'));a=cat.city(ident(asdict(r.get('loading')).get('city_id')))
    if demo:
        x=next((asdict(x) for x in aslist(r.get('unloading_list')) if asdict(x).get('point_type') in (0,1,2)),{})
        b=cat.geo(x.get('point_type',2),x.get('point_id'))
    else:b=matching_dest(r,q,cat)
    first,last=date_range(r.get('first_date'),r.get('last_date'))
    con=''
    if not demo and r.get('show_contacts') is True:
        wanted={r.get('contact_id1'),r.get('contact_id2')}
        con='; '.join(x for x in (names_of_contact(c) for c in aslist(account.get('contacts')) if isinstance(c,dict) and c.get('id') in wanted) if x)
    bodyid=trans.get('car_type');ids=[bodyid] if isinstance(bodyid,int) else []
    price=number(r.get('true_price'));currency=cat.currency(r.get('true_currency_id'))
    return {'id':str(r.get('truck_id') or ''),'kind':'truck','origin':a,'dest':b,'body_ids':ids,'bodies':cat.body_names(ids),'weight':number(trans.get('weight')),'volume':number(trans.get('volume')),
            'date_from':first,'date_to':last,'date':first+(' – '+last if last and last!=first else ''),'rate':f'{price:g} {currency}' if price and price>0 else '',
            'rate_options':[{'amount':price,'label':''}] if price and price>0 else [],'rate_currency':currency,'rate_currency_id':r.get('true_currency_id'),
            'firm':'Demo transport' if demo else firm.get('firm_name') or firm.get('full_name') or str(r.get('ati_id')),'ati_id':'' if demo else str(r.get('ati_id') or ''),'score':None if demo else firm.get('score'),'claims':None if demo else 0,'contact':con,'note':str(r.get('note') or '')[:1000] if not demo else '',
            'updated':str(r.get('updated_at') or ''),'demo':bool(demo),'source':'ATI.SU · Demo' if demo else 'ATI.SU · bo‘sh transport'}
