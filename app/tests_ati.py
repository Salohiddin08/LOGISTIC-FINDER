"""Offline official-schema fixtures. Never calls live ATI or prints credentials."""
import copy,tempfile,unittest,threading
from pathlib import Path
from datetime import date,timedelta
from ati_client import *
from ati_service import ATIService
from ati_matcher import *
from store import Store
from index28 import Index
from fx import Exchange,parse_cbu,usd_amount,rate_display,summary_display,currency_from_attributes

DAY=(date.today()+timedelta(days=1)).isoformat()
END=(date.today()+timedelta(days=3)).isoformat()
def cargo(id='a',firm='11',dest=102,updated='2026-01-01T00:00:00Z',weight=22):
    return {'cargo_id':id,'ati_id':firm,'updated_at':updated,'route':{'loading':{'city_id':101,'dates':{'type':'from-date','first_date':DAY,'last_date':END},'cargos':[{'cargo_id':1,'name':'Оборудование','weight':{'type':'tons','quantity':weight},'volume':{'quantity':82}}]},'unloading':{'city_id':dest},'way_points':[]},'truck':{'body_types':[7],'required_capacity':weight,'trucks_count':1,'adr':0},'payment':{'type':'without-bargaining','currency_type':3,'cash':4300},'contacts':[1]}
def firm(ati='11',score=4.8,cl=0,lite=0,pos=25):
    return {'ati_id':ati,'firm_name':'Test Firm '+ati,'score':score,'claims_count':cl,'leveled_claims_count':lite,'position_in_city':pos}
def truck(id='t',firm='11',weight=24,car_type=7,dest=102):
    return {'truck_id':id,'ati_id':firm,'loading':{'city_id':101},'unloading_list':[{'point_type':2,'point_id':dest,'visible':True}],'first_date':DAY+'T00:00:00Z','last_date':END+'T00:00:00Z','transport':{'weight':weight,'volume':90,'car_type':car_type},'show_contacts':True,'contact_id1':1,'updated_at':'2026-01-01T00:00:00Z'}
class Fixture:
    def __init__(self):
        self.cargo_pages={0:[cargo()],100:[],200:[]};self.total=1;self.firms={'11':firm()};self.trucks=[truck()];self.black=[];self.bad_load=None;self.bad_truck=None;self.calls=[];self.last_query=None;self.account={'11':{'ati_id':'11','contacts':[{'id':1,'name':'Fixture Contact','telephone':'TEST-PHONE'}],'passport':{'negative_points_sum':0}}}
    def __call__(self,method,path,params,body):
        self.calls.append((method,path))
        if path==LOADS:
            if self.bad_load:raise self.bad_load
            return {'total':self.total,'cargos':copy.deepcopy(self.cargo_pages.get(params['skip'],[]))[:params['take']]}
        if path==TRUCKS:
            self.last_query=body
            if self.bad_truck and params.get('demo')!='true':raise self.bad_truck
            return {'trucks':copy.deepcopy(self.trucks),'total_count':len(self.trucks),'hidden_count':0,'accounts':copy.deepcopy(self.account)}
        if path==CITIES:
            return {'cities':[{'city_id':i,'name':{101:'Смоленск',102:'Ташкент',103:'Алматы',104:'Берлин',105:'Минск'}.get(i,'Город'),'country_id':{101:1,102:2,103:3,104:4,105:5}.get(i,1),'region_id':i+1000} for i in body['ids']]}
        if path==COUNTRIES:return {'countries':[{'country_id':i,'iso_3166_alpha2':{1:'RU',2:'UZ',3:'KZ',4:'DE',5:'BY'}[i],'name':{1:'Россия',2:'Узбекистан',3:'Казахстан',4:'Германия',5:'Беларусь'}[i]} for i in body['ids']]}
        if path==REGIONS:return {'regions':[{'region_id':i,'name':'Область '+str(i)} for i in body['ids']]}
        if path==CAR_TYPES:return [{'dictionary_item_id':7,'attributes':{'car_type':'Тент','mask':'8'}},{'dictionary_item_id':8,'attributes':{'car_type':'Реф','mask':'16'}}]
        if path==LOADING_TYPES:return [{'dictionary_item_id':1,'attributes':{'load_type':'Задняя'}}]
        if path==CURRENCY:return [{'dictionary_item_id':3,'attributes_dictionary':{'iso_4217_code':'USD'}}]
        if path==LISTS:return [{'type':2,'id':'00000000-0000-4000-8000-000000000000','elements':[{'ati_id':i} for i in self.black]}]
        if path==FIRMS:return [self.firms[i] for i in body if i in self.firms]
        if path==SUGGEST:return {'suggestions':[{'type':1,'city':{'id':101}}] if 'Смоленск' in body['prefix'] else [{'type':1,'city':{'id':102}}]}
        if path=='/v1.0/firms/11/contacts/1/summary':return {'name':'Fixture Contact','phone':'TEST-PHONE'}
        raise AssertionError(path)

class ATIIntegration(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.f=Fixture()
        self.s=ATIService(Path(self.tmp.name),self.f);self.s.configure({'token':'fixture-token','remember':False})
    def tearDown(self):
        self.s.stop_loads()
        if self.s.scan_thread:self.s.scan_thread.join(5)
        self.tmp.cleanup()
    def load(self,**q):return self.s.browse_loads({'mode':'refresh',**q})
    def query(self,**q):return {'from_id':101,'to_id':102,'body_ids':[7],'min_weight':22,'min_volume':82,'date_from':DAY,'date_to':END,**q}
    def test_empty(self):
        self.f.cargo_pages[0]=[];self.f.total=0
        r=self.load();self.assertEqual(r['rows'],[]);self.assertEqual(self.s.load_status['code'],'ok')
    def test_expired_token(self):
        self.f.bad_load=ATIError('unauthorized','Expired fixture')
        with self.assertRaises(ATIError) as cm:self.load()
        self.assertEqual(cm.exception.code,'unauthorized');self.assertEqual(self.s.load_status['code'],'unauthorized');self.assertEqual(self.s.rows,{})
    def test_forbidden_independent(self):
        self.f.bad_truck=ATIError('forbidden','Forbidden fixture')
        self.assertEqual(len(self.load()['rows']),1)
        with self.assertRaises(ATIError) as cm:self.s.search_trucks(self.query())
        self.assertEqual(cm.exception.code,'forbidden');self.assertEqual(self.s.load_status['code'],'ok');self.assertEqual(self.s.truck_status['code'],'forbidden')
        self.assertNotIn(('POST',TRUCKS),self.f.calls[:-1])
    def test_check_independent(self):
        self.f.bad_truck=ATIError('forbidden','Denied')
        s=self.s.check();self.assertEqual(s['loads']['code'],'ok');self.assertEqual(s['trucks']['code'],'forbidden')
    def test_original_cargo_card(self):
        cid='d3750153-1275-47b0-80f2-60ea787c35a2'
        self.f.cargo_pages[0]=[cargo(cid)]
        self.f.cargo_pages[0][0]['cargo_number']='12345'
        row=self.load()['rows'][0]
        self.assertEqual(row['card_url'],'https://loads.ati.su/loadinfo/'+cid)
        self.assertEqual(row['cargo_number'],'12345')
        self.assertNotIn('fixture-token',row['card_url'])
        self.assertEqual(cargo_card_url(cid.upper()),row['card_url'])
        for invalid in ('cargo-1','https://example.test/',cid+'?token=oops','..',None,123):
            self.assertEqual(cargo_card_url(invalid),'')
    def test_invalid_cargo_id_does_not_create_link(self):
        row=self.load()['rows'][0]
        self.assertEqual(row['card_url'],'')
    def test_duplicate_updates(self):
        self.f.total=150;self.f.cargo_pages[100]=[cargo(updated='2026-01-02T00:00:00Z',weight=23)]
        r=self.load();self.assertEqual(len(r['rows']),1);self.assertEqual(r['rows'][0]['weight'],23)
    def test_duplicate_becomes_rate_request(self):
        self.f.total=150;x=cargo(updated='2026-01-02T00:00:00Z');x['payment']['type']='rate-request';self.f.cargo_pages[100]=[x]
        self.assertFalse(self.load()['rows'])
    def test_rate_request_date(self):
        self.f.cargo_pages[0][0]['route']['loading']['dates']['type']='rate-request'
        self.assertFalse(self.load()['rows'])
    def test_scope(self):
        self.f.cargo_pages[0]=[cargo('a',dest=102),cargo('b',dest=103),cargo('c',dest=104)]
        self.f.total=3
        self.assertEqual(len(self.load()['rows']),2)
        self.assertEqual(len(self.s.browse_loads({'mode':'filter','scope':'uz'})['rows']),1)
    def test_bad_firm(self):
        self.f.firms.update({'12':firm('12',4.5),'13':firm('13',4.9,1),'14':firm('14',4.9,0,1),'15':firm('15',4.9,0,0,0),'16':firm('16',4.9)})
        self.f.black=['16'];self.f.cargo_pages[0]=[cargo(str(i),str(i)) for i in range(11,18)];self.f.total=7
        self.assertEqual([x['ati_id'] for x in self.load()['rows']],['11'])
    def test_missing_claim_count(self):
        del self.f.firms['11']['claims_count'];self.assertFalse(self.load()['rows'])
    def test_unknown_trust(self):
        self.s.client.transport=lambda method,path,params,body: (_ for _ in ()).throw(ATIError('forbidden','Denied')) if path==LISTS else self.f(method,path,params,body)
        with self.assertRaises(ATIError) as cm:self.load()
        self.assertEqual(cm.exception.code,'trust_unavailable')
    def test_cargo_to_truck(self):
        r=self.load()['rows'][0]
        self.f.trucks=[truck('good'),truck('too-light',weight=20),truck('wrong-body',car_type=8),truck('wrong-dest',dest=103),truck('bad-firm',firm='12')]
        self.f.firms['12']=firm('12',score=4.0)
        q={'from_id':r['origin']['id'],'to_id':r['dest']['id'],'body_ids':r['body_ids'],'min_weight':r['min_weight'],'min_volume':r['volume'],'date_from':r['date_from'],'date_to':r['date_to']}
        result=self.s.search_trucks(q)
        self.assertEqual([x['id'] for x in result['rows']],['good'])
        self.assertEqual(self.f.last_query['filter']['weight']['min'],22);self.assertEqual(self.f.last_query['filter']['truck_type'],8)
        self.assertEqual(self.f.last_query['filter']['from']['id'],101)
        self.assertIn('TEST-PHONE',result['rows'][0]['contact'])
    def test_demo(self):
        self.f.bad_truck=ATIError('forbidden','Denied')
        r=self.s.search_trucks(self.query(demo=True));self.assertTrue(r['demo']);self.assertTrue(r['rows'][0]['demo']);self.assertFalse(r['rows'][0]['contact'])
    def test_hidden_contact(self):
        self.f.trucks[0]['show_contacts']=False
        self.assertEqual(self.s.search_trucks(self.query())['rows'][0]['contact'],'')
    def test_contact_on_demand(self):
        r=self.load()['rows'][0]
        self.assertFalse(r['contact']);self.assertIn('TEST-PHONE',self.s.load_contact({'id':r['id']})['contact'])
    def test_bulk_contact_only_listed_ids(self):
        self.f.cargo_pages[0][0]['contacts']=[1,2]
        row=self.load()['rows'][0]
        paths=[]
        def transport(method,path,params,body):
            paths.append(path)
            if path=='/v1.0/firms/11/contacts/summary':
                return [{'contact_id':1,'name':'Listed','phone':'TEST-PHONE-1'},{'contact_id':2,'name':'Name only'},{'contact_id':3,'name':'Unlisted','phone':'UNLISTED-NUMBER'}]
            return self.f(method,path,params,body)
        self.s.contact_client.transport=transport
        r=self.s.load_contact({'id':row['id']})
        self.assertIn('TEST-PHONE-1',r['contact'])
        self.assertNotIn('UNLISTED',r['contact'])
        self.assertEqual(paths,['/v1.0/firms/11/contacts/summary'])
    def test_name_only_contact(self):
        row=self.load()['rows'][0]
        def transport(method,path,params,body):
            if '/contacts/' in path:return {'name':'Fixture contact'}
            return self.f(method,path,params,body)
        self.s.contact_client.transport=transport
        r=self.s.load_contact({'id':row['id']})
        self.assertEqual(r['contact'],'');self.assertEqual(r['status'],'name_only');self.assertIn('Telefon',r['message'])
    def test_busy_contact_does_not_queue(self):
        row=self.load()['rows'][0]
        started=threading.Event();release=threading.Event()
        def hold():
            with self.s.contact_lock:
                started.set();release.wait(2)
        worker=threading.Thread(target=hold);worker.start()
        try:
            self.assertTrue(started.wait(1))
            t=time.monotonic();r=self.s.load_contact({'id':row['id']})
            self.assertEqual(r['status'],'busy');self.assertLess(time.monotonic()-t,.2)
        finally:release.set();worker.join(2)
    def test_dangerous_excluded(self):
        self.f.cargo_pages[0][0]['truck']['adr']=3
        self.assertFalse(self.load()['rows'])
    def test_token_not_in_state(self):
        self.assertNotIn('fixture-token',str(self.s.state()));self.s.configure({'clear':True});self.assertFalse(self.s.state()['configured'])
    def test_geography_suggest(self):
        r=self.s.suggestions({'query':'Smolensk'});self.assertEqual(r['cities'][0]['id'],101)
    def test_late_page_2610(self):
        self.f.total=2610
        self.f.cargo_pages={i:[cargo('irrelevant'+str(i),dest=104)] for i in range(0,2600,100)}
        self.f.cargo_pages[2600]=[cargo('late')]
        result=self.s.start_loads({})
        self.assertTrue(result['started'])
        self.s.scan_thread.join(10)
        r=self.s.poll_loads({})
        self.assertFalse(r['scanning']);self.assertEqual(r['scanned'],2610)
        self.assertEqual([x['id'] for x in r['rows']],['late'])
        self.assertEqual(r['rejections']['route'],26)
    def test_large_result_paging_and_filter_cache(self):
        from unittest.mock import patch
        base=self.load()['rows'][0]
        self.s.load_view=tuple(dict(base,id=str(i),updated=f'{i:05}',weight=22 if i%2 else 24) for i in range(2626))
        q={'scope':'all','ui_size':60,'ui_page':1}
        with patch('ati_service.local_load_filter',wraps=local_load_filter) as filt, patch.object(self.s,'_with_contact',wraps=self.s._with_contact) as decorate:
            first=self.s.poll_loads(q)
            self.assertEqual(first['filtered_count'],2626);self.assertEqual(first['ui_pages'],44)
            self.assertEqual(len(first['rows']),60);self.assertEqual(filt.call_count,2626);self.assertEqual(decorate.call_count,60)
            last=self.s.poll_loads(dict(q,ui_page=44))
            self.assertEqual(len(last['rows']),46);self.assertEqual(filt.call_count,2626);self.assertEqual(decorate.call_count,106)
            self.assertEqual(first['rows'][0]['id'],'2625');self.assertEqual(last['rows'][-1]['id'],'0')
            r=self.s.poll_loads(dict(q,weight_min=24))
            self.assertEqual(r['filtered_count'],1313);self.assertEqual(filt.call_count,5252)
            self.s.load_view=self.s.load_view[:-1]
            r=self.s.poll_loads(dict(q,weight_min=24))
            self.assertEqual(r['verified_total'],2625);self.assertEqual(filt.call_count,7877)
    def test_geography_and_trust_checks_overlap(self):
        firm_started=threading.Event();geo_started=threading.Event()
        def delayed(method,path,params,body):
            if path==FIRMS:
                firm_started.set()
                if not geo_started.wait(1):raise AssertionError('Geography not concurrent')
            if path==CITIES:
                geo_started.set()
                if not firm_started.wait(1):raise AssertionError('Firm check not concurrent')
            return self.f(method,path,params,body)
        self.s.client.transport=delayed
        self.s.start_loads({});self.s.scan_thread.join(3)
        self.assertFalse(self.s.scanning)
        self.assertEqual(self.s.load_status['code'],'ok')
        self.assertEqual(len(self.s.poll_loads({'ui_size':60})['rows']),1)
    def test_public_catalog_restore(self):
        self.s.cache_enabled=True;self.load()
        self.s.reset()
        self.assertTrue(self.s.cat.body_loaded)
        self.assertTrue(self.s.cat.currency_loaded)
        self.assertEqual(self.s.cat.body_names([7]),['Тент'])
        self.assertEqual(self.s.cat.currency(3),'USD')
        self.assertTrue(self.s.truck_cat.body_loaded)
        self.assertEqual(self.s.load_view,())
    def test_nonblocking_poll_and_trucks(self):
        started=threading.Event();release=threading.Event()
        def slow(method,path,params,body):
            if path==LOADS:started.set();release.wait(5)
            return self.f(method,path,params,body)
        self.s.client.transport=slow
        self.s.start_loads({});self.assertTrue(started.wait(2))
        try:
            t=time.monotonic();r=self.s.poll_loads({})
            self.assertTrue(r['scanning']);self.assertLess(time.monotonic()-t,.5)
            self.assertEqual(len(self.s.search_trucks(self.query())['rows']),1)
        finally:release.set()
        self.s.scan_thread.join(3);self.assertTrue(self.s.poll_loads({})['rows'])
    def test_belarus_uzbekistan(self):
        r=cargo('minsk');r['route']['loading']['city_id']=105
        self.f.cargo_pages[0]=[r]
        rows=self.load(origin='беларус',dest='uzbekiston')['rows']
        self.assertEqual(len(rows),1);self.assertEqual(rows[0]['origin']['country'],'BY')
        self.assertFalse(self.s.poll_loads({'scope':'ru'})['rows'])
    def test_country_autocomplete(self):
        def suggest(method,path,params,body):
            if path==SUGGEST:
                self.assertEqual(body['suggestion_types'],7)
                return {'suggestions':[{'type':4,'country':{'id':5}}]}
            return self.f(method,path,params,body)
        self.s.suggest_cat.client.transport=suggest
        d=self.s.suggestions({'query':'belarus'})['cities'][0]
        self.assertEqual(d['type'],0);self.assertEqual(d['country'],'BY')
    def test_country_truck(self):
        r=truck();r['loading']['city_id']=105
        r['unloading_list']=[{'point_type':0,'point_id':2,'visible':True}]
        self.f.trucks=[r]
        q=self.query(from_id=5,from_type=0,to_id=2,to_type=0)
        out=self.s.search_trucks(q)
        self.assertEqual(len(out['rows']),1)
        self.assertEqual(self.f.last_query['filter']['from']['type'],0)
        self.assertEqual(out['rows'][0]['dest']['country'],'UZ')
    def test_negative_passport_rejected(self):
        self.f.account['11']['passport']['negative_points_sum']=-1
        out=self.s.search_trucks(self.query())
        self.assertFalse(out['rows']);self.assertEqual(out['rejections']['risk'],1)
    def test_background_error_explained(self):
        self.f.bad_load=ATIError('forbidden','Denied')
        self.s.start_loads({});self.s.scan_thread.join(3)
        out=self.s.poll_loads({})
        self.assertEqual(out['status']['code'],'forbidden')
        self.assertIn('Bosqich:',out['status']['message'])
        self.assertFalse(out['rows'])
    def test_expanded_scope_and_filters(self):
        x=cargo('normal');x['distance']=3200;x['truck']['load_type']='ftl';x['truck']['body_loading']={'types':[1]}
        outside=cargo('outside',dest=104);domestic=cargo('domestic',dest=101)
        self.f.cargo_pages[0]=[x,outside,domestic];self.f.total=3
        self.assertEqual([r['id'] for r in self.load()['rows']],['normal'])
        result=self.s.poll_loads({'scope':'all'})
        self.assertEqual(result['verified_total'],3);self.assertEqual(len(result['rows']),3)
        self.assertEqual(len(self.s.poll_loads({'scope':'regional'})['rows']),2)
        self.assertEqual(len(self.s.poll_loads({'body_ids':[7],'weight_min':21,'weight_max':23,'volume_min':80,'date_from':DAY,'distance_max':3300,'payment':'cash','loading_id':1,'load_type':'ftl'})['rows']),1)
        for q in ({'weight_min':23},{'volume_max':80},{'body_ids':[8]},{'date_from':'2099-01-01'},{'payment':'advance'},{'loading_id':2},{'distance_max':3000},{'company':'Unknown Firm'}):
            self.assertFalse(self.s.poll_loads(q)['rows'],q)
        self.assertEqual(self.s.loading_catalog()['types'][0]['id'],1)
    def test_radius(self):
        r=self.load()['rows'][0]
        r['origin'].update(lat=54.78,lon=32.04)
        self.assertTrue(local_load_filter(r,{'origin_radius':30,'origin_center':{'lat':54.8,'lon':32}},self.s.cat))
        self.assertFalse(local_load_filter(r,{'origin_radius':1,'origin_center':{'lat':54.8,'lon':32}},self.s.cat))
        self.assertFalse(local_load_filter(r,{'origin_radius':100,'origin_center':{}},self.s.cat))
    def test_progress_during_geography(self):
        ready=threading.Event();release=threading.Event()
        self.f.total=2621
        self.f.cargo_pages={0:[cargo()]}
        def delayed(method,path,params,body):
            if path==CITIES:ready.set();release.wait(4)
            return self.f(method,path,params,body)
        self.s.client.transport=delayed
        self.s.start_loads({})
        try:
            self.assertTrue(ready.wait(2))
            p=self.s.poll_loads({})
            self.assertTrue(p['scanning']);self.assertEqual(p['downloaded'],100)
            self.assertEqual(p['received'],1);self.assertEqual(p['scanned'],0)
            self.assertIsNone(p['eta']);self.assertGreaterEqual(p['elapsed'],0)
            self.assertTrue(p['phase'])
        finally:
            self.s.stop_loads();release.set();self.s.scan_thread.join(5)
    def test_public_geo_cache_only(self):
        self.s.cache_enabled=True;self.load()
        data=self.s.geo_cache.read_text(encoding='utf-8')
        self.assertNotIn('fixture-token',data);self.assertNotIn('TEST-PHONE',data)
        self.assertNotIn('Test Firm',data)
        self.assertIn('cities',data)
    def test_screenshot_56_verified_outside_filter(self):
        self.f.total=100
        self.f.cargo_pages[0]=[cargo('domestic-'+str(i),dest=101) for i in range(56)]
        for i in range(44):
            r=cargo('request-'+str(i));r['payment']['type']='rate-request'
            self.f.cargo_pages[0].append(r)
        self.s.start_loads({});self.s.scan_thread.join(3)
        q={'scope':'ru','origin':'rossiya','dest':'tashkent'}
        result=self.s.poll_loads(q)
        self.assertEqual(result['rows'],[])
        self.assertEqual(result['verified_total'],56)
        self.assertEqual(result['other_count'],56)
        self.assertEqual(result['other_rows'],[])
        self.assertEqual(result['route_counts'],[{'origin':'RU','dest':'RU','count':56}])
        self.assertEqual(result['rejections']['rate_request'],44)
        self.assertEqual(result['rejections']['route'],56)
        self.assertEqual(len(self.s.poll_loads({'scope':'all'})['rows']),56)
    def test_latin_country_and_city(self):
        self.load()
        self.assertEqual(len(self.s.poll_loads({'scope':'ru','origin':'rossiya','dest':'tashkent'})['rows']),1)
        self.assertEqual(len(self.s.poll_loads({'scope':'all','origin':'Россия','dest':'toshkent'})['rows']),1)
        self.assertFalse(self.s.poll_loads({'scope':'all','origin':'uzbekistan','dest':'rossiya'})['rows'])
        found=self.s.suggestions({'query':'toshkent'})
        self.assertTrue(found['cached']);self.assertEqual(found['cities'][0]['id'],102)
    def test_strict_geography_selected_region(self):
        self.load()
        row=self.s.load_view[0]
        a=dict(row['origin'],region='Московская область',region_id=999,id=101,name='Химки')
        b=dict(row['origin'],region='Тверская область',region_id=888,id=201,name='Тверь')
        center={'id':999,'type':1,'name':'Московская область'}
        q={'scope':'all','origin':'moskva ob','origin_center':center,'dest':'toshkent'}
        self.assertTrue(local_load_filter(dict(row,origin=a),q,self.s.cat))
        self.assertFalse(local_load_filter(dict(row,origin=b),q,self.s.cat))
        self.assertFalse(local_load_filter(dict(row,origin=b),dict(q,origin_center=None),self.s.cat))
        self.assertFalse(local_load_filter(row,{'scope':'all','origin':'мол'},self.s.cat))
        self.assertEqual(location_query('moskva ob'),'Московская область')
    def test_autocomplete_alias_and_typo(self):
        self.load()
        cat=self.s.suggest_cat
        cat.countries.update(self.s.cat.countries);cat.cities.update(self.s.cat.cities)
        cat.regions[999]={'name':'Московская область','country_id':1}
        cat.cities[777]={'name':'Москва','country_id':1,'region_id':999}
        self.assertEqual(cat.cached_suggestions('ozbe')[0]['country'],'UZ')
        self.assertEqual(cat.cached_suggestions('moskva ob')[0]['type'],1)
        self.assertEqual(cat.cached_suggestions('moskvaa')[0]['name'],'Москва')
        self.assertEqual(remote_prefix('ozbe'),'Узбекистан')
    def test_restricted_cargo_excluded(self):
        bad=cargo('restricted')
        bad['route']['loading']['cargos'][0]['name']='Алкогольные напитки'
        good=cargo('normal')
        good['route']['loading']['cargos'][0]['name']='Безалкогольные напитки'
        self.f.cargo_pages[0]=[bad,good];self.f.total=2
        self.assertEqual([r['id'] for r in self.load()['rows']],['normal'])
    def test_contacts_while_next_page_fetching(self):
        self.f.total=200;self.f.cargo_pages[100]=[cargo('later')]
        waiting=threading.Event();release=threading.Event()
        def delayed(method,path,params,body):
            if path==LOADS and params['skip']==100:
                waiting.set();release.wait(4)
            return self.f(method,path,params,body)
        self.s.client.transport=delayed;self.s.start_loads({})
        try:
            self.assertTrue(waiting.wait(2))
            deadline=time.monotonic()+2
            while not self.s.load_view and time.monotonic()<deadline:time.sleep(.005)
            self.assertTrue(self.s.load_view)
            self.assertTrue(self.s.scanning)
            t=time.monotonic();res=self.s.load_contact({'id':'a'})
            self.assertLess(time.monotonic()-t,.5)
            self.assertIn('TEST-PHONE',res['contact'])
            self.assertIn('TEST-PHONE',self.s.poll_loads({})['rows'][0]['contact'])
            before=len(self.f.calls);self.s.load_contact({'id':'a'});self.assertEqual(len(self.f.calls),before)
        finally:release.set();self.s.scan_thread.join(3)
        self.assertEqual(len(self.s.poll_loads({})['rows']),2)
    def test_contact_denied_not_fake(self):
        r=self.load()['rows'][0]
        def denied(method,path,params,body):
            if '/contacts/' in path:raise ATIError('forbidden','No permission')
            return self.f(method,path,params,body)
        self.s.contact_client.transport=denied
        result=self.s.load_contact({'id':r['id']})
        self.assertEqual(result['contact'],'');self.assertEqual(result['status'],'forbidden')
        with self.assertRaises(ATIError):self.s.load_contact({'id':'unknown'})
    def test_optional_dict_timeout_does_not_block_each_page(self):
        self.f.total=200;self.f.cargo_pages[100]=[cargo('later')]
        calls=[]
        def delayed(method,path,params,body):
            if path in (CAR_TYPES,CURRENCY):
                calls.append(path);raise ATIError('network','Fixture timeout')
            return self.f(method,path,params,body)
        self.s.client.transport=delayed
        self.s.start_loads({});self.s.scan_thread.join(3)
        self.assertEqual(len(self.s.poll_loads({})['rows']),2)
        self.assertEqual(calls.count(CAR_TYPES),1);self.assertEqual(calls.count(CURRENCY),1)
    def test_rub_conversion_ati_all_payment_options(self):
        # Explicit fixture exchange rate, NOT the live market rate.
        snapshot={'available':True,'status':'ok','date':'2026-12-17','usd_uzs':'12000','rub_uzs':'150','rub_per_usd':'80'}
        class FakeFX:
            def snapshot(self):return snapshot
        self.s.exchange=FakeFX()
        self.f.cargo_pages[0][0]['payment'].update(currency_type=919,rate_without_vat=240000,rate_with_vat=264000,cash=200000)
        def currencies(method,path,params,body):
            if path==CURRENCY:return [{'dictionary_item_id':919,'attributes_dictionary':{'currency_name':'Российский рубль','short_name':'руб.'}}]
            return self.f(method,path,params,body)
        self.s.client.transport=currencies
        r=self.load()['rows'][0]
        self.assertIn('≈ 3 000.00 USD (240 000 RUB) · QQSsiz',r['display_rate'])
        self.assertIn('≈ 3 300.00 USD (264 000 RUB) · QQS bilan',r['display_rate'])
        self.assertIn('≈ 2 500.00 USD (200 000 RUB) · Naqd',r['display_rate'])
        self.assertIn('240000 RUB',r['rate']);self.assertNotIn('USD',self.s.rows[r['id']]['rate'])
        self.assertIn('2026-12-17',r['fx_note'])
        snapshot.update(usd_uzs='15000',rub_per_usd='100')
        self.assertIn('≈ 2 400.00 USD',self.s.poll_loads({})['rows'][0]['display_rate'])
    def test_usd_unchanged_unknown_currency_never_guessed(self):
        snapshot={'available':True,'status':'ok','date':'2026-12-17','usd_uzs':'12000','rub_uzs':'150','rub_per_usd':'80'}
        self.s.exchange=type('FX',(),{'snapshot':lambda _:snapshot})()
        r=self.load()['rows'][0]
        self.assertEqual(r['display_rate'],'4 300 USD · Naqd')
        self.assertNotIn('fx_note',r)
        unknown=rate_display({'rate':'240000 ATI valyuta #1','rate_options':[{'amount':240000,'label':''}],'rate_currency':'ATI valyuta #1'},snapshot)
        self.assertNotIn('USD',unknown['display_rate'])
        self.assertEqual(currency_from_attributes({'iso_code':'CAD','symbol':'$'}),'CAD')
        self.assertIsNone(currency_from_attributes({'name':'рубль','code':'USD','iso_code':'RUB'}))
    def test_structured_price_options_and_distance(self):
        r=cargo('price')
        r['distance']=762
        r['payment'].update(type='with-bargaining',rate_with_vat=150000,rate_without_vat=120000,cash=100000,prepayment={'percent':80,'using_fuel':True},payment_mode={'type':'on-unloading'})
        self.f.cargo_pages[0]=[r]
        self.load()
        row=self.s.load_view[0]
        snapshot={'available':True,'usd_uzs':'12000','rub_uzs':'150','rub_per_usd':'80','date':'2026-12-17'}
        x=rate_display(row,snapshot,'RUB')
        self.assertEqual(len(x['price_cards']),3)
        self.assertEqual(x['price_cards'][1]['label'],'QQS bilan')
        self.assertEqual(x['price_cards'][1]['amount'],'150 000')
        self.assertEqual(x['price_cards'][1]['usd'],'1 875.00')
        self.assertEqual(x['price_cards'][1]['per_km'],'196.85')
        self.assertEqual(x['price_cards'][1]['usd_per_km'],'2.46')
        self.assertEqual(x['prepayment'],80)
        self.assertEqual(x['payment_mode'],'on-unloading')
        self.assertTrue(x['prepayment_fuel'])
        self.assertEqual(x['payment_type'],'with-bargaining')
        for missing in (None,0,-1):
            bad=rate_display(dict(row,distance=missing),snapshot,'RUB')
            self.assertTrue(all(p['per_km'] is None and p['usd_per_km'] is None for p in bad['price_cards']))
        nofx=rate_display(row,{'available':False},'RUB')
        self.assertEqual(nofx['price_cards'][1]['amount'],'150 000');self.assertIsNone(nofx['price_cards'][1]['usd'])
        self.assertIsNotNone(nofx['price_cards'][1]['per_km'])
        self.assertIsNone(nofx['price_cards'][1]['usd_per_km'])
    def test_verified_list_independent_of_route_filter(self):
        self.f.cargo_pages[0]=[cargo('first'),cargo('second',dest=101)];self.f.total=2
        self.load()
        filtered=self.s.poll_loads({'scope':'all','dest':'Ташкент'})
        self.assertEqual([r['id'] for r in filtered['rows']],['first'])
        checked=self.s.poll_loads({'scope':'all','verified_keyword':'Test Firm','ui_size':1,'ui_page':1})
        self.assertEqual(checked['filtered_count'],2);self.assertEqual(checked['ui_pages'],2)
        self.assertEqual(len(checked['rows']),1)
        none=self.s.poll_loads({'scope':'all','verified_keyword':'Does not exist'})
        self.assertEqual(none['rows'],[])
        self.assertEqual(none['other_rows'],[])
        self.assertEqual(self.s.poll_loads({'scope':'all','dest':'Ташкент'})['filtered_count'],1)
    def test_rub_telegram_and_summary_no_double_conversion(self):
        snapshot={'available':True,'date':'2026-12-17','status':'ok','usd_uzs':'12000','rub_uzs':'150','rub_per_usd':'80'}
        original={'rate':'240000 RUB','text':'240000 руб'}
        r=rate_display(original,snapshot)
        self.assertEqual(r['display_rate'],'≈ 3 000.00 USD (240 000 RUB)')
        self.assertEqual(original['rate'],'240000 RUB')
        self.assertEqual(rate_display({'rate':'4300 $'},snapshot)['display_rate'],'4 300 USD')
        self.assertEqual(rate_display({'rate':'4300 ?'},snapshot),{'rate':'4300 ?'})
        o=summary_display({'currency':'RUB','min':200000,'max':240000,'median':220000,'mean':220000},snapshot)
        self.assertEqual(o['usd']['median'],'2 750.00')
        missing=rate_display(original,{'available':False})
        self.assertEqual(missing['display_rate'],'240 000 RUB');self.assertNotIn('USD',missing['display_rate'])
        self.assertIn('olinmadi',missing['fx_note'])
    def test_migrate_favorites(self):
        old=Path(self.tmp.name)/'old.sqlite3';o=Store(old)
        o.insert(1,4,time.time(),'test','','Москва → Ташкент\nГруз: ткань\nТент')
        o.crm({'chat':1,'mid':4},'Kelishildi','Izoh',True);o.add_history({'kind':'cargo'});o.db.close()
        new=Index(Path(self.tmp.name)/'new.sqlite3');self.assertEqual(new.migrate(old),1)
        self.assertEqual(new.search('cargo',0,fav=True)[0]['note'],'Izoh');self.assertEqual(len(new.history()),1);new.db.close()
class FXTests(unittest.TestCase):
    today=date(2026,12,17)
    feed=[{'Date':'17.12.2026','Ccy':'USD','Nominal':'1','Rate':'12000'},
          {'Date':'17.12.2026','Ccy':'RUB','Nominal':'100','Rate':'15000'}]
    def test_nominal_and_effective_date(self):
        alt=[{'Date':'18.12.2026','Ccy':'USD','Nominal':1,'Rate':'18000'},
             {'Date':'18.12.2026','Ccy':'RUB','Nominal':1,'Rate':'300'}]
        quote=parse_cbu(alt+self.feed,self.today)
        self.assertEqual(quote['date'],'2026-12-17')
        self.assertEqual(str(usd_amount('240000',dict(quote,available=True))),'3000.00')
        with self.assertRaises(ValueError):parse_cbu(self.feed,date(2026,12,26))
        with self.assertRaises(ValueError):parse_cbu([self.feed[0],dict(self.feed[1],Date='16.12.2026')],self.today)
    def test_async_public_cache_and_failure(self):
        with tempfile.TemporaryDirectory() as d:
            waiting=threading.Event();release=threading.Event()
            def fetch():
                waiting.set();release.wait(2);return self.feed
            x=Exchange(d,fetch=fetch,today=lambda:self.today)
            t=time.monotonic();r=x.snapshot()
            self.assertLess(time.monotonic()-t,.3)
            self.assertFalse(r['available']);self.assertTrue(waiting.wait(1))
            release.set();x.worker.join(3);self.assertTrue(x.snapshot(False)['available'])
            self.assertEqual(x.snapshot(False)['rub_per_usd'],'80')
            def fail():raise OSError('simulated offline')
            y=Exchange(d,fetch=fail,today=lambda:self.today)
            self.assertTrue(y.snapshot(False)['available'])
            y.trigger();y.worker.join(3);self.assertEqual(y.snapshot(False)['status'],'cached')
            z=Exchange(d,fetch=fail,today=lambda:date(2026,12,26))
            z.trigger();z.worker.join(3);self.assertFalse(z.snapshot(False)['available'])
    def test_invalid_feed(self):
        for data in ({},[],[dict(self.feed[0],Rate='0'),self.feed[1]],[self.feed[0],dict(self.feed[1],Nominal='0')]):
            with self.assertRaises(ValueError):parse_cbu(data,self.today)
if __name__=='__main__':unittest.main(verbosity=2)
