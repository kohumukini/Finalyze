import re
import pytest

from pathlib import Path

from backend.services.chunk import clean_markdown, chunk_doc, split_tables, chunk_section, _split_text
from backend.core.config import PROSE_MAX_CHUNK_SIZE, OVERLAP_SIZE

# FILES = sorted(Path(__file__).parent.glob("fixtures/*.md"))

# @pytest.mark.skipif(not FILES, reason = "run seed.py first")
# @pytest.mark.parametrize("path", FILES, ids = lambda p: p.stem)
# def test_chunker(path): 
#     raw = path.read_text(encoding = "utf-8")
#     cleaned = clean_markdown(raw)
#     output = chunk_doc(cleaned)
    
#     average_length = sum(len(text) for text in output) / len(output)
#     longest_chunk = max(output, key=len)
#     smallest_chunk = min(output, key=len)
    
#     print(average_length)
#     print(len(longest_chunk))
#     print(len(smallest_chunk))
    
#     assert len(longest_chunk) <= PROSE_MAX_CHUNK_SIZE, longest_chunk
#     assert len(smallest_chunk) >= 50, smallest_chunk
    
#region Testing Data - Split Tables Function
BREADCRUMB = "[PART III | ITEM 7]"
TARGET_CHARS = 1000
MAX_CHARS = 1300    
SMALL_TABLE = (
    "| Year | Revenue |\n"
    "| --- | --- |\n"
    "| 2025 | $300 |\n"
    "| 2026 | $200 |\n"
)

INTRO_TEXT = "The following graph provides information concerning average sales per warehouse over a 10-year period."

LARGE_TABLE = """
| Average Sales Per Warehouse* |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| (Sales In Millions) |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| Year Opened | # of Whses |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 2025 | 24 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | $ | 192 |
| 2024 | 29 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | $ | 170 | 192 |  |
| 2023 | 23 |  |  |  |  |  |  |  |  |  |  |  |  |  |  | $ | 151 | 166 |  | 186 |  |
| 2022 | 23 |  |  |  |  |  |  |  |  |  |  |  |  | $ | 150 | 158 |  | 179 |  | 201 |  |
| 2021 | 20 |  |  |  |  |  |  |  |  |  |  | $ | 140 | 158 |  | 172 |  | 187 |  | 210 |  |
| 2020 | 13 |  |  |  |  |  |  |  |  | $ | 132 | 152 |  | 184 |  | 193 |  | 215 |  | 240 |  |
| 2019 | 20 |  |  |  |  |  |  | $ | 129 | 138 |  | 172 |  | 208 |  | 216 |  | 226 |  | 242 |  |
| 2018 | 21 |  |  |  |  | $ | 116 | 119 |  | 141 |  | 172 |  | 202 |  | 214 |  | 231 |  | 245 |  |
| 2017 | 26 |  |  | $ | 121 | 142 |  | 158 |  | 176 |  | 206 |  | 237 |  | 247 |  | 262 |  | 277 |  |
| 2016 & Before | 715 | $ | 159 | 165 |  | 179 |  | 186 |  | 197 |  | 223 |  | 254 |  | 263 |  | 274 |  | 287 |  |
| Totals | 914 | $ | 159 | $ | 163 | $ | 176 | $ | 182 | $ | 192 | $ | 217 | $ | 245 | $ | 252 | $ | 260 | $ | 272 |
|  |  | 2016 |  | 2017 |  | 2018 |  | 2019 |  | 2020 |  | 2021 |  | 2022 |  | 2023 |  | 2024 |  | 2025 |  |
|  |  | Fiscal Year |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| *First year sales annualized. |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 2017 and 2023 were 53-week fiscal years but have been normalized for purposes of comparability. |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
"""

#endregion
    
def test_table_splitter(): 
    result = split_tables(LARGE_TABLE, BREADCRUMB, TARGET_CHARS, MAX_CHARS, INTRO_TEXT)
    joined_output = "\n".join(result)
    original_lines = [stripped for line in LARGE_TABLE.splitlines() if (stripped := line.strip())]
    missing = [line for line in original_lines if line not in joined_output]
    
    assert isinstance(result, list)
    assert all("Average Sales" in s for s in result)
    assert all(INTRO_TEXT in s for s in result)
    assert all(s.startswith(BREADCRUMB) for s in result)
    assert not missing, f"Lost lines during split: {missing}"
    assert all(len(s) <= MAX_CHARS for s in result)

#region Testing Data - Section Chunker
ALLOWED_PARTS = ("I", "II", "III")
MAX_ITEM = 14

TEXT_WITH_HEADER = """
# PART I

### Item 1A—Risk Factors

The risks described below could materially and adversely affect our business, financial condition and results of operations. We could also be affected by additional risks that apply to all companies operating in the U.S. and globally, as well as other risks that are not presently known to us or that we currently consider to be immaterial. These Risk Factors should be carefully reviewed in conjunction with Management's Discussion and Analysis of Financial Condition and Results of Operations in Item 7 and our consolidated financial statements and related notes in Item 8 of this Report.

**Business and Operating Risks**

**We are highly dependent on the financial performance of our U.S. and Canadian operations.**

Our financial and operational performance is highly dependent on our U.S. and Canadian operations, which comprised 86% and 84% of net sales and operating income in 2025. Within the U.S., we are highly dependent on our California operations, which comprised 26% of U.S. net sales in 2025. Our California market, in general, has a larger percentage of higher volume warehouses as compared to our other domestic markets. Any substantial slowing or sustained decline in these operations could materially adversely affect our business and financial results. Declines in financial performance of our U.S. operations, particularly in California, and our Canadian operations could arise from, among other things: slow growth or declines in comparable warehouse sales (comparable sales); negative trends in operating expenses, including increased labor, healthcare and energy costs; failing to meet targets for warehouse openings; cannibalizing existing locations with new warehouses; shifts in sales mix toward lower gross margin products; changes or uncertainties in economic conditions in our markets, including higher levels of unemployment and depressed home values; and failing to consistently provide high quality and innovative new products.

**We may be unsuccessful implementing our growth strategy, including expanding our business in existing markets and new markets, and integrating acquisitions, which could have an adverse impact on our business, financial condition and results of operations.**

Our growth is dependent, in part, on our ability to acquire property and build or lease new warehouses and depots. We compete with other retailers and businesses for suitable locations. Local land use and other regulations restricting the construction and operation of our warehouses and depots, as well as local community actions opposed to the location of our warehouses or depots at specific sites and the adoption of local laws restricting our operations and environmental regulations, may impact our ability to find suitable locations and increase the cost of sites and of constructing, leasing and operating warehouses and depots. We also may have difficulty negotiating leases or purchase agreements on acceptable terms. With continued growth in global demand for electricity and water stress in certain regions, we may have difficulty securing long-term utility contracts for new buildings or incur additional costs due to onsite generation and storage requirements. In addition, certain jurisdictions have enacted or proposed laws and regulations that would prevent or restrict the operation or expansion plans of certain large retailers and warehouse clubs, including us. Failure to effectively manage these and other similar factors may affect our ability to timely build or lease and operate new warehouses and depots, which could have a material adverse effect on our future growth and profitability.

We seek to expand in existing markets to attain a greater overall market share. A new warehouse may draw members away from our existing warehouses and adversely affect their comparable sales performance, member traffic, and profitability.

We intend to continue to open warehouses in new markets. Associated risks include difficulties in attracting members due to a lack of familiarity with us, attracting members of other wholesale club operators, our lesser familiarity with local member preferences, and seasonal differences in the market. Entry into new markets may bring us into competition with new competitors or with existing competitors with a large, established market presence. We cannot ensure that new warehouses and new e-commerce sites will be profitable and future profitability could be delayed or otherwise materially adversely affected.

We have made and may continue to make investments and acquisitions to improve the speed, accuracy and efficiency of our supply chains and delivery channels. The effectiveness of these investments can be less predictable than opening new locations and might not provide the anticipated benefits or desired rates of return.
"""

LARGE_TEXT_LARGE_PROSE = """
# PART II

### Item 7—Management's Discussion and Analysis of Financial Condition and Results of Operations

(amounts in millions, except per share, share, percentages and warehouse count data)

**Overview**

Management's Discussion and Analysis of Financial Condition and Results of Operations (MD&A) is intended to promote understanding of the results of operations and financial condition. MD&A is provided as a supplement to, and should be read in conjunction with, our consolidated financial statements and the accompanying Notes to Financial Statements (Part II, Item 8 of this Form 10-K). This section generally discusses the results of operations for 2025 compared to 2024. For discussion related to the results of operations and changes in financial condition for 2024 compared to 2023 refer to Part II, Item 7, Management's Discussion and Analysis of Financial Condition and Results of Operations in our fiscal year 2024 Form 10-K, which was filed with the Securities and Exchange Commission (SEC) on October 9, 2024.

We believe that the most important driver of our profitability is increasing net sales, particularly comparable sales. Net sales includes our core merchandise categories (foods and sundries, non-foods, and fresh foods), warehouse ancillary (gasoline, pharmacy, optical, food court, hearing aids, and tire installation) and other businesses (e-commerce, business centers, travel, and other). E-commerce and business center sales are allocated to the appropriate merchandise categories in the Net Sales discussion. The 2% reward associated with Executive membership reduces net sales and is allocated to the category in which the reward is generated (core merchandise categories, warehouse ancillary, and other businesses). Comparable sales is defined as net sales from warehouses open for more than one year, including remodels, relocations and expansions, and sales related to e-commerce sites operating for more than one year. The measure is intended as supplemental information and is not a substitute for net sales presented in accordance with U.S. generally accepted accounting principles (U.S. GAAP) and should be reviewed in conjunction with results reported in accordance with U.S. GAAP. Comparable sales growth is achieved through increasing shopping frequency from new and existing members and the amount they spend on each visit (average ticket). Sales comparisons can also be particularly influenced by certain factors that are beyond our control: fluctuations in currency exchange rates (with respect to our international operations) and inflation or deflation in the cost of gasoline and associated competitive conditions. The higher our comparable sales exclusive of these items, the more we can leverage our selling, general and administrative (SG&A) expenses, reducing them as a percentage of sales and enhancing profitability. Generating comparable sales growth is foremost a question of making available the right merchandise at the right prices, a skill that we believe we have repeatedly demonstrated over the long-term. Another substantial factor in net sales growth is the health of the economies in which we do business, including the effects of inflation or deflation, especially the United States. Net sales growth and gross margins are also impacted by competition, which is vigorous and widespread, across a wide range of global, national and regional wholesalers and retailers, including those with e-commerce operations. While we cannot control or reliably predict general economic health or changes in competition, we believe that we have been successful historically in adapting our business to these changes, such as through adjustments to our pricing and merchandise mix, including increasing the penetration of our private-label items, and through online offerings.

Our philosophy is to provide our members with quality goods and services at competitive prices. We do not focus in the short-term on maximizing prices charged, but instead seek to maintain what we believe is a perception among our members of our “pricing authority” – consistently providing the most competitive values. Our net sales and gross margin are influenced in part by our merchandising and pricing strategies in response to cost increases. Those strategies can include, but are not limited to, working with our suppliers to share in absorbing cost increases, earlier-than-usual purchasing and in greater volumes, sourcing in the countries and regions where items are sold, as well as passing cost increases on to our members. Our investments in merchandise pricing may include reducing prices on merchandise to drive sales or meet competition and holding prices steady despite cost increases instead of passing the increases on to our members, negatively impacting gross margin and gross margin as a percentage of net sales (gross margin percentage) in the near term. Our e-commerce business, domestically and internationally, has a lower gross-margin percentage than our warehouse operations.

Government actions in various countries relating to tariffs affect the costs of some of our merchandise. The degree of our exposure is dependent on (among other things) the type of goods, rates imposed, and timing of the tariffs. Higher tariffs are more likely to adversely impact rather than improve our results.

We believe our gasoline business enhances traffic in our warehouses; it generally has a lower gross margin percentage and lower SG&A expense relative to our non-gasoline businesses. A higher penetration of gasoline sales will generally lower our gross margin percentage. Generally, rising gasoline prices benefit net sales growth which, given the higher sales base, negatively impacts our gross margin percentage but decreases our SG&A expenses as a percentage of net sales. A decline in gasoline prices has the inverse effect.

We also achieve net sales growth by opening new warehouses. As our warehouse base grows and available and desirable sites become more difficult to secure, square footage growth becomes a comparatively less substantial component of growth. Negative aspects of such growth include lower initial operating profitability relative to existing warehouses and cannibalization of sales at existing warehouses when openings occur in existing markets. Our rate of square footage growth is generally higher in many of our foreign markets, due to the smaller base in those markets, and we expect that to continue.

The membership format is integral to our business and profitability. This format is designed to reinforce member loyalty and provide continuing fee revenue. The extent to which we achieve growth in our membership base, increase the penetration of Executive memberships, and sustain high renewal rates materially influences our profitability. Our renewal rate, which excludes affiliates of Business members, is a trailing calculation that captures renewals during the period seven to eighteen months prior to the reporting date. Our paid-membership growth rate may be adversely impacted when warehouse openings occur in existing markets as compared to new markets. Our worldwide renewal rate is adversely impacted by membership growth in newer international markets and a higher penetration of memberships sold online, including through digital membership promotions, which renew at a slightly lower rate on average.

Our financial performance depends heavily on controlling costs. While we believe that we have achieved successes in this area, some significant costs are partially outside our control, particularly health care and utility expenses. With respect to the compensation of our employees, our philosophy is not to seek to minimize their wages and benefits. Rather, we believe that achieving our longer-term objectives of reducing employee turnover, increasing productivity and enhancing employee satisfaction requires maintaining compensation levels that are better than the industry average for much of our workforce. This may cause us, for example, to absorb costs that other employers might seek to pass through to their workforces. Because our business operates on very low margins, modest changes in various items in the consolidated statements of income, particularly merchandise costs and SG&A expenses, can have substantial impacts on net income.
"""

BREADCRUMB = "[PART II | Item 7]"

#endregion
    
# def test_section_chunker(): 
#     result = chunk_section(TEXT_WITH_HEADER)
#     large_text_result = chunk_section(LARGE_TEXT_LARGE_PROSE)
    
#     print([len(c) for c in result])
    
#     assert isinstance(result, list)
#     assert "[PART I | Item 1A]" in result[0]
#     assert all("[PART I | Item 1A]" in c for c in result)
#     assert all("[PART II | Item 7]" in c for c in large_text_result)
#     assert len("\n\n".join(large_text_result)) > len(LARGE_TEXT_LARGE_PROSE)
#     assert all(len(c) < PROSE_MAX_CHUNK_SIZE for c in large_text_result)
    
def test_text_splitter(): 
    result = _split_text(LARGE_TEXT_LARGE_PROSE, MAX_CHARS, OVERLAP_SIZE)
    
    bad_items = [c for c in result if BREADCRUMB in c]
    missing_content = [c for c in result if c not in LARGE_TEXT_LARGE_PROSE]
    
    for c in result: 
        print("=== CHUNK SPLIT ===")
        print(len(c))
        print("First 100 chars:", c[:100])
        print("Last 100 chars:", c[-100:])
        print()
    
    assert all(len(c) <= MAX_CHARS for c in result)
    assert not bad_items, f"Found ({len(bad_items)}) pieces with a breadcrumb. Examples: {[c for c in bad_items]}"
    assert not missing_content, f"Found ({len(missing_content)}). Examples: {[c for c in missing_content]}"
    assert all(
        any(curr.startswith(prev[i:]) for i in range(len(prev)))
        for prev, curr in zip(result, result[1:])
    ), "No overlap between consecutive chunks"

@pytest.mark.parametrize("text", [
    "word\n" * 200,
    "x" * 500,
    "hi " + "x" * 500,
    "a" * 150 + " " + "b" * 300,
])
def test_text_splitter_always_finishes(text):
    result = _split_text(text, 200, 20)

    assert len(result) > 1
    assert all(0 < len(c) <= 200 for c in result)
