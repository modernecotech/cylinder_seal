Cylinder Seal
=============

**As Iraq produces more of what people want, how can every resident gain the purchasing power to enjoy it?**

Cylinder Seal proposes creating digital Iraqi dinars alongside additional goods and services delivered in Iraq. A person can choose food, clothing, repairs, childcare, a family outing or an Iraqi digital service without first finding paid employment. The national simulation credits the resident and pays the supplier in the same settlement. Production and purchases already paid for cannot create another credit.

Domestic orders give producers a reason to invest. Better machinery, designs, science and creative work can make goods more affordable, improve service and help Iraqi firms win foreign customers. Export receipts pay for external needs such as imported machinery. Ownership dividends depend on realised income and remain separate from the resident claim.

[Run the national simulation](national/) · [How the accounts work](national/SETTLEMENT.md) · [Combined institutional proposal](docs/combined-institutional-proposal.md) · [الخلاصة بالعربية](#خلاصة-لصناع-القرار)

### How one Iraqi industry can finance another

Local families try a new sport. Overseas clubs buy a season, then order Iraqi equipment and subscribe to an Iraqi league app. The teams can fund open research from their earnings. A failed trial still costs money. [Explore 14 proposals and follow three through the national accounts](national/VENTURES.md), from dates to inspection technology, sport to software and heritage to interactive learning.

### One month in a household

A family of four requests 400,000 IQD of additional domestic deliveries. Local suppliers can fill 360,000 IQD this month. The family receives and spends that amount in the same settlement. The other 40,000 IQD remains an unmet claim.

| Household statement | IQD |
| --- | ---: |
| Additional digital IQD created on delivery | +360,000 |
| Locally processed food | −180,000 |
| Household goods and repairs | −60,000 |
| Other necessities | −40,000 |
| Activities and personal choices | −80,000 |
| Net change to previously saved money | **0** |

The merchants collectively receive 360,000 IQD. That money can circulate again. Counting both the credit and the purchases as output would double the value of the delivery. These figures illustrate the mechanism.

**The Iraqi food supplier’s invoice** allocates 180,000 IQD to ingredients and packaging (90,000), staff and distribution (45,000), equipment renewal (20,000), tax (10,000), public machinery rental (5,000) and retained earnings (10,000). Only 15,000 reaches the two public recipients. Automation can lower the price or fund better service and shared returns once its operating and replacement bills are paid.

### Does the country produce enough, and where does the money go?

The default case starts from resident orders. It estimates matching local supply after existing commitments. A public issuer creates IQD for additional deliveries. The Treasury can retire outstanding IQD out of collected surplus. Oil receipts, taxes and dividends have their own accounts.

| Births falling 1% annually, at 2024 prices | 2030 | 2050 |
| --- | ---: | ---: |
| Illustrative monthly claim per resident in IQD | 100,000 | 100,000 |
| New IQD per resident per month in the production model | 23,266 | 48,248 |
| IQD paid under the earlier revenue rule for comparison | 4,802 | 10,554 |
| Estimated monthly need after usable services in the production model | 208,068 | 212,591 |

In 2050 the issuer creates **37.34 trillion IQD** for additional domestic deliveries. The Treasury retires 14.75 trillion IQD from earlier issues. The year closes with 254.43 trillion IQD outstanding. Services and current credits cover **30.44%** of modelled living costs without earnings or dividends. The model assumes that half of spare capacity can fill these orders at fixed prices. It cannot establish actual service access or price stability. [Compare the rules and test spending from savings](national/SETTLEMENT.md#what-changes-the-result).

These are simulated claims. The [payment prototypes](docs/payment-scenarios.md) operate separately. The project confers no authority to issue currency or make payments.

خلاصة لصناع القرار
------------------

**كيف تتحوّل زيادة الإنتاج في العراق إلى قدرة شرائية لكلّ مقيم، حتى من دون وظيفة؟**

يقترح مشروع «الختم الأسطواني» إصدار دنانير عراقية رقمية جديدة عند تسليم سلع وخدمات محلية إضافية يختارها السكان. يُضاف المبلغ إلى حساب المقيم ويُسدّد للمورّد في العملية نفسها. ولا يُحتسب المنتج المدفوع ثمنه من قبل مرة ثانية. تبقى حصيلة الصادرات بالعملة الأجنبية منفصلة لتمويل الآلات والمدخلات المستوردة.

في المسار الافتراضي، ينخفض عدد الولادات بنسبة ١٪ سنوياً. يبلغ متوسط الإصدار الشهري للفرد ٢٣٬٢٦٦ ديناراً عام ٢٠٣٠ و٤٨٬٢٤٨ ديناراً عام ٢٠٥٠، من أصل ١٠٠ ألف دينار مفترضة. وتبلغ الحاجة الشهرية بعد الخدمات نحو ٢١٢٬٥٩١ ديناراً في عام ٢٠٥٠. وتغطي الخدمات والإصدار معاً نحو ٣٠٫٤٤٪ من كلفة المعيشة من دون أجور أو أرباح موزّعة. ويبلغ الرصيد القائم من الإصدار الجديد نحو ٢٥٤٫٤٣ تريليون دينار في نهاية عام ٢٠٥٠. تفترض المحاكاة ثبات الأسعار وإمكان استخدام نصف الطاقة الإنتاجية الفائضة، ولا تثبت استقرار الأسعار أو وصول الخدمات إلى الجميع.

[الموجز المؤسسي بالعربية](INSTITUTIONAL_BRIEF_AR.md)

### Run the comparison

From the repository root with Python 3.13, run

```sh
python3 -B national
python3 -B national --audit
```

Open `national/output/iraq/index.html` and compare production-linked issue with Treasury funding, a circulation ceiling, lower available supply and withdrawals from savings. Select **Full national study** to trace the orders through ten household categories.

[How gains reach residents](national/PROSPERITY.md) · [Scenario and replay guide](national/README.md) · [Earlier research and books](EARLIER_STUDIES.md)
