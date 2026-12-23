"""Rules that assign a service type and a canonical part to the text of a card row (Russian / Uzbek).  First match wins."""
import re
def norm(x):
    x=str(x).lower().replace('ё','е'); x=re.sub(r'[«»"“”()]',' ',x); return re.sub(r'\s+',' ',x).strip()
SERVICE=[ # consumables of planned maintenance
 ('topup',r'долив|дол\.|антифриз|дистил|тосол|фреон|жидкость|присадк|атф|atf|гидравл'),
 ('TO-2',r'возд\w*\.? фильтр|фильтр возд|фильтр топл|топл\w* фильтр|газ\w* фильтр|фильтр\w* газ|фильтр для очист|фильтр.?влаго|свеч|трансм|фильтр кондиц|фильтр салон'),
 ('TO-1',r'смазка|масл(?!.*(корпус|радиат))|фильтр масл(?!.*(корпус|радиат))|shell|15w40|10w40|maximus|vulcan|vulkan|castrol')]
PART=[
 ('clutch release bearing',r'выжимн'),('clutch servo repair kit',r'(рем\.?.?ком\w*\.?|рем-комплект).*(пгу|вилк)'),('clutch master cylinder',r'гл\w*\.? ?цилиндр|гл\. ц'),('clutch servo',r'пгу(?!.*шланг)|пневмогидроус'),
 ('clutch basket and disc',r'корзин|ферод|фередо|диск сцеп|фрикцион'),
 ('battery',r'аккум(?!.*(камер))|акб(?!.*клем)'),
 ('leaf spring',r'лист.*ресс|рессор\w*.?лист|ресс\w* лист'),('spring bushing',r'втулк\w*.*рессор'),('spring pin',r'палец|пальц|сварк'),
 ('brake pad wear sensor',r'датчик.*(износ|колод|наклад)'),('brake pads',r'(колодк|накладк|наклад)(?!.*пружин)'),('brake chamber',r'тормоз\w* камер|энергоак'),
 ('brake valve',r'кран'),('brake disc or mechanism',r'тормоз\w*\.? ?(\(.*\) )?(диск|механ|опорн|веду)'),('shock absorber',r'амортиз'),('stabiliser bushing',r'втулк\w*.*стабил|сальник\w* стабил'),
 ('universal joint',r'крестов'),('cardan shaft',r'кардан'),('belt',r'ремень|ремни'),('belt tensioner',r'натяж'),
 ('radiator',r'радиатор(?!.*фильтр)'),('thermostat',r'термостат'),('water pump',r'помпа|вод\w*\.? насос|насос\w* вод'),('cooling fan',r'вентилятор(?!.*(датчик|подшип))|датчик включ\w* вент'),
 ('coolant pipe',r'труб|патруб'),('injector',r'инжектор|форсунк|распылит'),('turbocharger',r'турбо'),('ignition coil',r'катушк|бабин'),('throttle',r'дроссел'),
 ('oxygen sensor',r'кислород|ngk'),('sensor',r'датчик'),('gearbox shaft bearing',r'подшип.*(i.?вал|перв|т.?вал)'),('hub bearing',r'подшип.*ступ|805733|566427'),('bearing',r'подшип|лопус'),
 ('starter',r'стартер|бендикс|втягив'),('alternator',r'генератор'),('air compressor',r'компрессор'),('air spring',r'пневмоподуш'),('engine or gearbox mount',r'подушк'),
 ('oil filter housing',r'корпус\w* мас|фильтр.*корпус'),('engine gasket',r'прокладк|герметик|сальник'),('engine internals',r'гильза|поршн|вкладыш|кольца|клапан|цпг|головка|гбц|притир|заглушка'),
 ('glass',r'стекл|зеркал'),('hose',r'шланг|рвд|рукав')]
TYRE=re.compile(r'шина|шину|шины|а/ш|westlake|покрышк|\d{2,3}(/\d\d)? ?r ?22|диска колес|запаска')
def classify(name,cat='',note='',unit='',qty=None):
    n=norm(name); extra=norm(f"{cat or ''} {note or ''}"); both=n+' '+extra
    if re.search(r'^\d{4} йил|ремонтга кирди|алмашди:|двигатель ремонт|ремонт двигател|ёзилмаган|езилмаган',n): return 'note',''
    if re.search(r'ўчирил|учирил',n): return 'deleted',''
    if TYRE.search(n): return 'tyre','tyre'
    if re.search(r'авария|аварий|дтп',both): kind='accident'
    elif re.search(r'(\d{3} ?(lba|vaa|dba|eba|tba|uba)|\d{3} ?(га|дан)).*(олиб|берил|ўтказ)|(олиб|берил).*(lba|uba) ?га',both) and re.search(r'\bга\b|lba га',both) and 'дан' not in both: kind='transfer'
    else: kind=''
    for k,rx in PART:
        if re.search(rx,n) and not (k=='radiator' and 'антифриз' in n) and not re.search(r'^(воздушн|масло|фильтр воз|антифриз)',n): return kind or 'unscheduled',k
    for k,rx in SERVICE:
        if re.search(rx,n):
            if k=='TO-1' and (re.search(r'долив|дол\.',both) or ('масло' in n or 'shell' in n) and 'литр' in str(unit) and qty is not None and qty<=8): return 'topup',''   # an oil change takes 18-25 l
            return kind or k,''
    return kind or 'unscheduled','other'
