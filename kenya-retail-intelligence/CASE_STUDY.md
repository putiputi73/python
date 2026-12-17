# Case Study: Kenya Retail Intelligence Dashboard

## Executive summary

This project demonstrates how a retail transaction dataset can be transformed into a decision-support dashboard. A reproducible Python data generator creates illustrative transaction records for a fictional multi-branch retailer. Pandas calculates commercial metrics, Plotly produces interactive visualisations, and Streamlit makes the analysis accessible through a browser.

**[Open the live dashboard](https://python-dpvgtqjbycxyjipxcqcldu.streamlit.app/)**

**Important:** The dataset is synthetic. The project does not report actual performance by Kenyan retailers, counties or customers. Any KSh values shown are illustrative and must not be presented as observed market evidence.

## Dashboard preview

![Live dashboard overview](images/dashboard-overview.webp)

*Captured from the deployed Streamlit app; all transaction values are synthetic and illustrative.*

## 1. Business context

A retail manager may have transaction records but lack a consolidated view of performance. Typical management questions include:

- How much revenue and gross profit are generated during a selected period?
- Which branches and categories contribute most to sales?
- Are high-revenue products also generating strong gross profit?
- How does the sales mix change over time?
- Which payment methods account for the largest share of transaction value?

The dashboard was designed to make these questions answerable through filters and visual summaries.

## 2. Data and methodology

The project generates a reproducible dataset of 5,000 product-line records across a fictional eight-branch network. The simulated period runs from January 2024 to December 2025.

The data model includes:

- Transaction identifier and date
- Branch and county
- Product category and product
- Units sold, unit selling price and unit cost
- Payment method and customer segment

The simulated branches are located in Nairobi CBD, Westlands, Mombasa, Kisumu, Nakuru, Eldoret, Thika and Nyeri. Product categories include electronics, home, grocery and personal care.

### Processing workflow

1. **Generation:** NumPy creates repeatable sample transactions using a fixed random seed.
2. **Preparation:** Pandas parses dates and calculates revenue, cost of goods sold and gross profit.
3. **Metric engineering:** Gross margin is calculated as gross profit divided by revenue.
4. **Exploration:** Records are grouped by month, branch, category, product and payment method.
5. **Presentation:** Streamlit displays interactive KPI cards, charts, filters and a CSV export.
6. **Quality checks:** The app reports missing values, duplicate transaction IDs and the filtered date range; automated tests check key data and metric behaviour.

## 3. Analytical measures

| Measure | Calculation | Management use |
|---|---|---|
| Revenue | Units × unit selling price, summed | Sales volume in monetary terms |
| COGS | Units × unit cost, summed | Direct product cost |
| Gross profit | Revenue − COGS | Contribution before operating expenses |
| Gross margin | Gross profit ÷ revenue | Gross profitability relative to sales |
| Units sold | Sum of units | Product movement |

Gross profit should not be confused with net profit. The model excludes operating expenses such as rent, payroll, utilities, taxes and financing costs.

## 4. Dashboard and decision use

### Overall performance

The KPI cards provide a quick view of revenue, gross profit, gross margin and units sold for the selected filters. Managers can narrow the reporting period and compare selected branches, categories or payment methods.

### Time trends

The monthly trend chart supports review of changes in revenue and gross profit. In a real business, this can inform seasonal planning, promotional calendars and stock replenishment. A sustained decline would warrant investigation rather than an automatic conclusion about its cause.

### Category and product performance

Category revenue and the top-products table help identify where sales value is concentrated. Management should review revenue alongside gross profit: a product with high sales may still have a relatively weak margin.

### Branch performance

Branch comparisons provide a starting point for investigating differences in sales. A fair operational comparison should also consider branch size, trading days, footfall, staffing, local demand and operating costs.

### Payment mix

The payment chart summarises sales value by payment method. A real retailer could use this view to plan payment reconciliation and understand how customers settle purchases. It should be reconciled to till and payment-provider records before financial reporting.

## 5. Recommendations for a real retailer

The following are proposed analytical actions, not findings from real Kenyan retail data:

1. Review products with high revenue but low gross margin before increasing promotional activity.
2. Compare branch performance using normalised measures such as revenue per trading day and gross profit per square metre, where reliable data exists.
3. Investigate month-to-month changes alongside promotions, stock availability, holidays and price changes.
4. Reconcile payment-method totals against point-of-sale and payment-provider settlement records.
5. Extend the data model to include inventory balances, returns, discounts, supplier lead times and operating expenses.

## 6. Limitations

- All records are synthetic and generated from assumed product prices, costs and probability distributions.
- No real customer, retailer, supplier or payment-provider information is used.
- The model does not include stock on hand, stock-outs, returns, discounts or operating expenses.
- The simulated branch mix and transaction patterns should not be treated as representative of Kenya's retail sector.
- The dashboard is a portfolio prototype and is not connected to a live point-of-sale system.

## 7. Tools and skills demonstrated

Python, Pandas, NumPy, Streamlit, Plotly, data modelling, data cleaning, KPI development, exploratory data analysis, data visualisation, automated testing, GitHub version control and cloud deployment.

## 8. Future development

The next iteration could introduce a relational data model, SQL queries, inventory analysis, customer cohorts, forecast evaluation, scheduled data refresh, authentication and a deployment pipeline with monitored tests.

## Project links

- [Live dashboard](https://python-dpvgtqjbycxyjipxcqcldu.streamlit.app/)
- [Source repository](https://github.com/putiputi73/python/tree/main/kenya-retail-intelligence)
- [Dashboard code](https://github.com/putiputi73/python/blob/main/kenya-retail-intelligence/app.py)
- [Data generator](https://github.com/putiputi73/python/blob/main/kenya-retail-intelligence/generate_data.py)
