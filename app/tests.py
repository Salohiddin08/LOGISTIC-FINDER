import unittest,time,tempfile,sqlite3
from pathlib import Path
from engine import classify,parse,split_ads,score_query
from index28 import Index
BAD=['Жиззахдан\nНаманганга\nЮк бор тент фура\nШопрлар алокага', 'Surxandaryodan Namanganga tuz bor 2ta fura kk', 'TOYTEPADAN NAMANGAN GA MDF BOR TENT FUR\nKERAK', 'КУШИМЧА ЮК\nКУЙЛИКДАН\nНАМАНГАНГА\n3 Т КУКУРУЗ БОР\nФУРА ТЕНТ КЕРАК', 'TOYTEPADAN NAMANGAN GA MDF BOR TENT FUR\nKERAK', 'TOWKENDAN NAMANGAN CHUSTGA METALLOM BOR TENTOVKA / CHAKMAN / ISUZU SHAFYORLAAA ALOQAGA CHIQILAAA!!!', 'Кукондан\nНаманганга\n25 тонна юк бор\nТент Фура керак', 'TOWKENDAN NAMANGAN CHUSTGA METALLOM BOR TENTOVKA / CHAKMAN / ISUZU SHAFYORLAAA ALOQAGA CHIQILAAA!!!', 'Namangan—Segeli 2ta\nNamangan ——-Yangi yol 2ta\ntent yoki ref\nSrochna shaf kk', 'NAMANGANDAN\nTOSHKENGA\nARMATURA\nBOR FURA\nKK', 'Кукон Саховатдан\nНаманган Косонсойга\n25 тонна кепак бор\nТентовка фура керак', 'НАМАНГАН УЙЧИДАН\nЯЙПАНГА\nЮК БОР\nПЛИТА 12 ТА\nТЕНТ ФУРА\nПЛАШАДКА КЕРАК', 'ДЕНОВ НАМАНГАН\nКАРОМ БОР\nСПОЧНО ФУРА КК', 'БУХОРО ДАН КРАСНОЯРСК ИЙГА ЮК 1 ТА РЕФ КЕРАК АВАНС 4000\nНАМАНГАНДАН ИРКУТСКИЙГА ЮК 1 ТА РЕФ КЕРАК', 'Андижондан Наманганга юк бор тола тент фура керак 2та срочно']
class ParserTests(unittest.TestCase):
    def test_past_false_positives(self):
        for t in BAD:
            with self.subTest(t=t):
                self.assertEqual(classify(t),'cargo')
                self.assertNotEqual(parse(t)['kind'],'truck')
    def test_trucks(self):
        for t in [
            'Moskvada tent bor. Toshkentga yuradi.',
            'Moskivada mashina bor',
            'Minskdan Toshkentga Ref fura bor yuk bo‘lsa olinadi.',
            'chelyabinskda Seshanbaga 2 ta mega 105 tent boshaydi',
            'Ташкент Бишкек паравоз бор 19 тон 127 куб',
            'Уфа → Ташкент свободный реф',
            'Ташкентга Москвадан фура бор',
            'Moskva ref boshaydi',
            'Есть свободная фура в Москве',
        ]:
            with self.subTest(t=t):self.assertEqual(classify(t),'truck')
    def test_unknown(self):
        for t in ['ALASH TOSHKNT 4 TA TENT','Раменскида Yuk bormi','акалар кмда манчжурияда мощина бор ?','Машина занята','tent bor? kimda','fura topildi','tent 82 m3']:
            with self.subTest(t=t):self.assertEqual(classify(t),'other')
    def test_routes(self):
        for t,a,b in [
            ('Moskvada tent bor. Toshkentga yuradi.','Москва','Ташкент'),
            ('Ташкентга Москвадан фура бор','Москва','Ташкент'),
            ('Ташкент Бишкек паравоз бор','Ташкент','Бишкек'),
            ('🇷🇺Сарапул (Удмуртия) - 🇺🇿Ташкент\nГруз: молоко\nНужен реф','Сарапул','Ташкент'),
            ('Нижнекамск — Бишкек\nГруз: Н/О химия\nТент / Реф','Нижнекамск','Бишкек'),
            ('Андижондан Наманганга юк бор тола тент фура керак','Андижан','Наманган'),
            ('TOWKENDAN NAMANGAN CHUSTGA METALLOM BOR TENTOVKA','Ташкент','Чуст'),
        ]:
            with self.subTest(t=t):self.assertEqual((parse(t)['origin'],parse(t)['dest']),(a,b))
    def test_special(self):
        self.assertEqual(classify('Алашанькоу → Махачкала\nОпасная химия ADR-3\nТент'),'special')
        self.assertEqual(classify('Нижнекамск — Бишкек\nГруз: неопасная химия\nТент'),'cargo')
    def test_split(self):
        x='🇧🇾 СОЛИГОРСК ➜ 🇺🇿 ТАШКЕНТ\nГруз: Заморозка\nРеф\n\n🇵🇱 ЛОДЗЬ ➜ 🇺🇿 БЕКАБАД\nГруз: Бытовая химия\nТент'
        v=split_ads(x);self.assertEqual(len(v),2);self.assertEqual([parse(t)['dest'] for t in v],['Ташкент','Бекабад'])
    def test_export(self):
        t='[09.12.2026 14:43] X: Moskivada mashina bor\n[09.12.2026 14:51] Y: Сарапул - Ташкент\nГруз: молоко\nНужен реф'
        self.assertEqual([classify(x) for x in split_ads(t)],['truck','cargo'])
    def test_no_reverse(self):
        r=parse('Moskvada tent bor. Toshkentga yuradi.')
        self.assertEqual(score_query(r,'Toshkent','Moskva','tent',False)[0],0)
        self.assertGreater(score_query(r,'Moskva','Toshkent','tent',False)[0],0)
    def test_partial(self):
        r=parse('Moskivada mashina bor')
        self.assertEqual(score_query(r,'Moskva','Toshkent','tent',False)[0],0)
        self.assertGreater(score_query(r,'Moskva','Toshkent','tent',True)[0],0)
    def test_quotes(self):
        r=parse('> Москва — Ташкент груз: техника\nМашина бор')
        self.assertEqual(r['kind'],'truck');self.assertFalse(r['origin'])
    def test_ambiguous_multi(self):
        r=parse('Namangan—Segeli 2ta\nNamangan ——-Yangi yol 2ta\ntent yoki ref\nSrochna shaf kk')
        self.assertEqual(r['kind'],'other')
class DatabaseTests(unittest.TestCase):
    def setUp(self):self.s=Index(':memory:')
    def tearDown(self):self.s.db.close()
    def test_separation(self):
        for i,t in enumerate(BAD):self.s.insert(1,i+1,time.time(),'test','',t)
        self.s.insert(1,100,time.time(),'test','https://t.me/test/100','Москва → Ташкент свободный тент')
        self.assertEqual(len(self.s.search('truck',0)),1)
        self.assertFalse(any(r['kind']=='truck' for r in self.s.search('cargo',0)))
        self.assertFalse(self.s.search('truck',0,origin='Наманган',dest='Ташкент'))
    def test_edit_delete_split(self):
        t='Минск → Ташкент\nГруз: техника\nТент\n\nРига → Ташкент\nГруз: продукты\nРеф'
        self.s.insert(1,7,time.time(),'test','https://t.me/test/7',t)
        self.assertEqual(len(self.s.search('cargo',0)),2)
        self.s.insert(1,7,time.time(),'test','https://t.me/test/7','Минск → Ташкент\nГруз: техника\nТент')
        self.assertEqual(len(self.s.search('cargo',0)),1)
        self.s.delete(1,[7]);self.assertFalse(self.s.search('cargo',0))
    def test_exact_partial(self):
        self.s.insert(1,1,time.time(),'test','','Москвa → Ташкент свободный тент')
        self.s.insert(1,2,time.time(),'test','','Moskivada tent bor')
        exact=self.s.search('truck',0,'Moskva','Toshkent','tent',False)
        allr=self.s.search('truck',0,'Moskva','Toshkent','tent',True)
        self.assertEqual(len(exact),1);self.assertEqual(len(allr),2)
        self.assertEqual(sum(r['match']=='possible' for r in allr),1)
    def test_dedup_and_rate(self):
        for i in range(2):self.s.insert(1,i+1,time.time(),'test','','Москва → Ташкент\nГруз: ткань\nТент\nСтавка 4000 $')
        self.assertEqual(len(self.s.search('cargo',0)),1)
        self.assertEqual(self.s.route_rates('Москва','Ташкент')[0]['median'],4000)
    def test_special_excluded(self):
        self.s.insert(1,1,time.time(),'test','','ADR-3\nГруз: Опасная химия\nТент')
        self.assertEqual(self.s.counts()[1],0)
if __name__=='__main__':unittest.main(verbosity=2)
