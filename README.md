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

Every additional domestic order that producers can fill releases digital IQD. A saved dinar remains available to its holder. It does not prevent another household buying something that Iraq can supply.

Under the population path with annual births falling by 1%, the simulation compares the original 100,000 IQD monthly order with orders based on the cost of living after usable services. Both use the same opening plant and population.

| 2050 outcome per resident | 100,000 IQD orders | Cost-of-living orders |
| --- | ---: | ---: |
| Average monthly digital IQD received | 100,000 | 173,836 |
| Purchasing power at opening prices, IQD | 76,186 | 126,265 |
| Average monthly need after services, IQD | 273,135 | 285,494 |
| Annual household purchases from all sources, 2024 USD | $3,339 | $3,800 |
| Living costs covered without wages or dividends | 41.67% | 63.88% |

**Filling a 100,000 IQD order still leaves most living costs uncovered.** With orders tied to the basket, producers face another $49.12bn of unmet annual demand at opening prices in 2050. The model identifies which goods and services are short and directs available tooling toward them. [Trace deliveries, investment, prices and savings](national/SETTLEMENT.md#what-changes-the-result).

**Can Iraq also win more overseas orders?** In the [combined investment experiment](national/PROSPERITY.md#supplying-households-and-winning-repeat-orders), services and unconditional credit cover all four groups’ bills from 2042. Every current order clears from 2048. In 2050, annual purchases reach $4,974 per resident and non-crude exports reach $443bn at 2024 prices. This path delays school construction and depends on imported equipment and repeat customers. Restricting deliveries to a quarter of spare capacity cuts coverage to 58.74%.

These are simulated claims. The [payment prototypes](docs/payment-scenarios.md) operate separately. The project confers no authority to issue currency or make payments.

خلاصة لصناع القرار
------------------

**كيف تتحوّل زيادة الإنتاج في العراق إلى قدرة شرائية لكلّ مقيم، حتى من دون وظيفة؟**

يقترح مشروع «الختم الأسطواني» إصدار دنانير عراقية رقمية جديدة عند تسليم سلع وخدمات محلية إضافية يختارها السكان. يُضاف المبلغ إلى حساب المقيم ويُسدّد للمورّد في العملية نفسها. ولا يُحتسب المنتج المدفوع ثمنه من قبل مرة ثانية. تبقى حصيلة الصادرات بالعملة الأجنبية منفصلة لتمويل الآلات والمدخلات المستوردة.

في مسار ينخفض فيه عدد الولادات بنسبة ١٪ سنوياً، يستطيع المنتجون عام ٢٠٥٠ تلبية طلبات بقيمة ١٠٠ ألف دينار شهرياً لكل مقيم. ومع الخدمات المتاحة، يغطي هذا المبلغ نحو ٤١٫٦٧٪ من تكاليف المعيشة من دون أجر أو أرباح موزّعة. وعند ربط الطلبات بتكلفة المعيشة بعد احتساب الخدمات، يبلغ متوسط الإصدار الشهري للفرد ١٧٣٬٨٣٦ ديناراً وترتفع التغطية إلى ٦٣٫٨٨٪. تُسجَّل المدّخرات في الحسابات ولا تُعطّل تلبية الطلبات الجديدة التي يستطيع المنتجون توفيرها. هذه نتائج محاكاة تعتمد على افتراضات بشأن الإنتاج والأسعار والادخار، ولا تثبت استقرار الأسعار أو وصول الخدمات إلى الجميع.

[الموجز المؤسسي بالعربية](INSTITUTIONAL_BRIEF_AR.md)

### Run the comparison

From the repository root with Python 3.13, run

```sh
python3 -B national
python3 -B national --audit
```

Open `national/output/iraq/index.html` and select **Order the cost of living** to see the ten household categories. Compare real deliveries, shortages, investment and the effect of households spending savings.

[How gains reach residents](national/PROSPERITY.md) · [Scenario and replay guide](national/README.md) · [Earlier research and books](EARLIER_STUDIES.md)
