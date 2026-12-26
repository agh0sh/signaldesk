"""Beginner Mode: plain-English layer for people new to stocks.

Design principle: a beginner does not need better predictions. They need to
know what they are actually buying, how much they could lose, how much to
put in, what the words mean, and protection from hype and scams.

Everything here is educational and generic — not financial advice, and never
a recommendation to buy or sell anything.
"""
from __future__ import annotations

import math

# ---------------------------------------------------------------- glossary
GLOSSARY = {
    "ticker": "The short code that identifies a stock, like NVDA for NVIDIA. "
              "It's what you type into a brokerage app to find it.",
    "share": "One unit of ownership in a company. Owning a share means you own "
             "a tiny slice of the whole business.",
    "fractional share": "Buying part of a share — e.g. $50 worth of a $500 stock. "
                        "Most modern brokerages allow this, so share price alone "
                        "doesn't decide what you can afford.",
    "market cap": "The total value of a company: share price × number of shares. "
                  "It tells you how big the company is, which share price alone doesn't.",
    "earnings": "A company's profit report, usually every three months. Prices often "
                "jump or drop right after, because the report surprises people either way.",
    "dividend": "Cash some companies pay shareholders regularly, like a small thank-you "
                "for owning the stock. Not all companies pay one.",
    "volatility": "How wildly a price swings. High volatility = big ups and downs. "
                  "It doesn't mean 'bad', it means 'bumpy ride'.",
    "ETF": "Exchange-traded fund: one purchase that holds many stocks at once, "
           "so you spread your risk instead of betting on a single company.",
    "index fund": "A fund that simply copies a market index (like the S&P 500's "
                  "500 big US companies) instead of trying to pick winners. "
                  "Usually very cheap to own, which is a big part of why they work.",
    "brokerage": "The app/company where you open an account to buy and sell stocks "
                 "(e.g. Fidelity, Schwab, Robinhood). Think of it as a bank account "
                 "that can hold investments.",
    "market order": "Buy/sell right now at whatever the current price is. Simple, "
                    "and fine for most beginners buying well-known stocks.",
    "limit order": "Buy/sell only at a price you set or better. More control, but "
                   "your order may never go through if the price doesn't reach it.",
    "diversification": "Not putting all your money in one place. If one company "
                       "has a terrible year, the rest of your investments can carry on.",
    "dollar-cost averaging": "Investing the same amount on a schedule (say $100/month) "
                             "instead of trying to guess the perfect day. Boring, "
                             "automatic, and it removes timing stress.",
    "bull / bear": "Bull = prices rising / people optimistic. Bear = prices falling / "
                   "people pessimistic. A 'bear market' is a drop of 20% or more.",
    "P/E ratio": "Price divided by earnings per share. A rough 'how expensive is this "
                 "stock compared to its profits' gauge. High isn't automatically bad, "
                 "low isn't automatically a bargain.",
}

# Curated one-liners for widely known tickers. Factual, generic, no hype.
# Anything not listed falls back to sector/industry data, then to an honest
# "we don't have a description" — never invented specifics.
COMPANY_DESCRIPTIONS = {
    "NVDA": "NVIDIA designs the graphics processors (GPUs) that power gaming, "
            "data centers, and most modern AI systems.",
    "AAPL": "Apple makes iPhones, Macs, and services like iCloud and the App Store.",
    "MSFT": "Microsoft makes Windows, Office, and the Azure cloud platform, and is "
            "a major investor in AI.",
    "AMZN": "Amazon runs the big online store you know, plus AWS, the largest "
            "cloud computing business.",
    "GOOGL": "Alphabet is Google's parent company — search, YouTube, Android, and ads.",
    "GOOG": "Alphabet is Google's parent company — search, YouTube, Android, and ads.",
    "META": "Meta runs Facebook, Instagram, and WhatsApp, and makes money mostly from ads.",
    "TSLA": "Tesla makes electric cars, batteries, and solar products.",
    "VKTX": "Viking Therapeutics is a small biotech company developing drugs, "
            "including a GLP-1 weight-loss treatment still in clinical trials. "
            "It has no approved products yet, so its value rides on trial results.",
    "SPY": "SPY is an ETF that holds the S&P 500 — roughly 500 large US companies "
           "in a single purchase.",
    "VOO": "VOO is Vanguard's S&P 500 index fund — roughly 500 large US companies "
           "in a single purchase, known for very low fees.",
    "QQQ": "QQQ is an ETF tracking the Nasdaq-100, the 100 largest non-financial "
           "companies on the Nasdaq — heavily weighted toward big tech.",
    "VTI": "VTI is Vanguard's total US stock market fund — thousands of US companies, "
           "big and small, in one purchase.",
    "BRK.B": "Berkshire Hathaway is Warren Buffett's holding company, owning insurers, "
             "railroads, utilities, and large stakes in other public companies.",
    "JPM": "JPMorgan Chase is the largest US bank — consumer banking, credit cards, "
           "and investment banking.",
    "WMT": "Walmart is the world's largest retailer — supercenters, groceries, and "
            "a growing online store.",
    "DIS": "Disney runs film/TV studios, theme parks, ESPN, and streaming services "
           "like Disney+.",
    "NFLX": "Netflix is the subscription streaming service for films and TV shows.",
    "AMD": "AMD designs computer processors and graphics chips that compete with "
           "Intel and NVIDIA.",
    "INTC": "Intel designs and manufactures computer processors — historically the "
            "dominant PC chip maker.",
    "COIN": "Coinbase runs a cryptocurrency exchange where people buy and sell "
            "assets like Bitcoin.",
    "PLTR": "Palantir builds data-analysis software used by governments and large "
            "companies.",
}

ETF_TICKERS = {"SPY", "VOO", "QQQ", "VTI", "IVV", "SCHD", "ARKK", "DIA", "IWM"}


def what_company_does(ticker: str, fundamentals: dict | None) -> str:
    t = (ticker or "").upper()
    if t in COMPANY_DESCRIPTIONS:
        return COMPANY_DESCRIPTIONS[t]
    f = fundamentals or {}
    name, sector, industry = f.get("name"), f.get("sector"), f.get("industry")
    if sector and industry:
        who = name or t
        return (f"{who} operates in the {industry} industry ({sector} sector). "
                "That's what the public data tells us — before buying, it's worth "
                "reading what they actually sell and who pays them.")
    if sector:
        who = name or t
        return (f"{who} is in the {sector} sector. We don't have a plain-English "
                "description from the data provider — look up what they sell and "
                "who their customers are before buying.")
    return ("We don't have a reliable description of this company from the data "
            "provider. That's a yellow flag for a beginner: if you can't explain "
            "what a company sells in one sentence, it's usually a sign to learn "
            "more before putting money in.")


def _money(x: float) -> str:
    return f"${x:,.2f}"


def what_you_buy(ticker: str, price: float) -> dict:
    t = (ticker or "").upper()
    coffees = price / 5.0
    if t in ETF_TICKERS:
        plain = (f"One share of {t} costs {_money(price)} (about {coffees:,.0f} coffees). "
                 "That one share is a bundle — a tiny slice of every company in the "
                 "fund, not a bet on a single business.")
    else:
        plain = (f"One share costs {_money(price)} (about {coffees:,.0f} coffees). "
                 f"Buying it makes you a part-owner of {t} — if the company does "
                 "well over time, your slice is worth more; if it struggles, less. "
                 "You don't need a whole share: most brokerages let you buy a "
                 "fraction, like $50 worth, so the share price doesn't lock you out.")
    return {"price": price, "coffees": round(coffees), "plain": plain,
            "is_etf": t in ETF_TICKERS}


def risk_meter(volatility_ann_pct, binary: bool = False) -> dict:
    """Traffic-light bumpiness meter from annualized volatility.

    Bad-month estimate: monthly sigma = annual / sqrt(12); a rough 'bad month'
    is about 1.65 sigma down (~1-in-20 months if returns were normal, which
    they aren't — labeled as an estimate, not a promise)."""
    if volatility_ann_pct is None:
        return {"level": None, "label": "Unknown", "color": "amber",
                "plain": "We don't have enough price history to say how bumpy "
                         "this ride is. Treat unknown as risky until proven otherwise.",
                "bad_month_drop_pct": None}
    v = float(volatility_ann_pct)
    bad_month = round(1.65 * v / math.sqrt(12), 1)
    if v < 20:
        level, label, color = 1, "Calm", "green"
        feel = "This has been a relatively calm ride — more savings-account-plus than roller coaster."
    elif v < 35:
        level, label, color = 2, "Normal stock bumpiness", "green"
        feel = "This moves like a typical big-company stock: noticeable ups and downs, rarely dramatic."
    elif v < 55:
        level, label, color = 3, "Bumpy", "amber"
        feel = "Expect real swings. Checking the price daily will feel like a mood ring."
    elif v < 80:
        level, label, color = 4, "Very bumpy", "amber"
        feel = "This swings hard. Big green days and big red days are both normal here."
    else:
        level, label, color = 5, "Roller coaster", "red"
        feel = "This is roller-coaster territory. Prices can move violently on news."
    plain = (f"{feel} Based on its recent swings, a rough bad month could mean "
             f"being down around {bad_month:.0f}% — that's an estimate from past "
             "movement, not a worst case. It can always be worse.")
    if binary:
        level, label, color = 5, "Coin-flip catalyst", "red"
        plain = ("This one's value hinges on a make-or-break event (like a drug "
                 "trial result). Think coin flip, not steady climb: great news can "
                 "send it soaring, bad news can cut it in half or worse, fast. "
                 f"Recent swings suggest a rough bad month around {bad_month:.0f}% "
                 "down, and a failed catalyst can be much worse than that.")
    return {"level": level, "label": label, "color": color, "plain": plain,
            "bad_month_drop_pct": bad_month,
            "volatility_ann_pct": round(v, 1)}


def verdict_plain(signal_label: str, signal_score, horizon: str) -> str:
    when = "the next few weeks" if horizon == "short" else "the coming months"
    if signal_label == "constructive":
        return (f"The recent trend looks healthy heading into {when}. That is not a "
                "promise it keeps rising — healthy trends end all the time — it just "
                "means the wind has been at its back lately.")
    if signal_label == "cautious":
        return (f"The recent trend looks weak heading into {when}. That doesn't mean "
                "it can't bounce back, but you'd be buying into a headwind, so be "
                "extra sure you understand why you want it.")
    return (f"Mixed picture for {when}: some signs point up, some down, and nobody "
            "honestly knows. That's normal — most stocks look like this most of "
            "the time. Anyone who tells you they're certain is selling something.")


def what_could_go_wrong(brief: dict) -> list[str]:
    tech = brief.get("snapshot") or {}
    out = []
    if brief.get("binary_catalyst_profile"):
        out.append("A single announcement (trial result, approval decision) could "
                   "cut the price in half overnight — or double it. You can't "
                   "diversify that away inside one stock.")
    vol = tech.get("volatility_30d_ann_pct")
    if vol and vol > 55:
        out.append("It swings a lot day to day, which tempts people to panic-sell "
                   "at the worst moment. The biggest beginner losses usually come "
                   "from selling scared, not from picking wrong.")
    pct_high = tech.get("pct_from_52w_high")
    if pct_high is not None and pct_high < -40:
        out.append(f"It's already down {abs(pct_high):.0f}% from its 52-week high. "
                   "Sometimes that's a bargain; sometimes the business is genuinely "
                   "in trouble. Find out which before assuming 'cheap'.")
    out.append("One company can have a terrible year even when the overall market "
               "is fine — a bad earnings report, a lawsuit, a better competitor. "
               "That's the core risk of single stocks vs funds.")
    out.append("If you might need this money within the next few years (rent, "
               "tuition, emergencies), a stock drop could force you to sell at a "
               "loss. Money with a deadline generally doesn't belong in stocks.")
    return out[:3]


def beginner_brief(brief: dict) -> dict:
    """Plain-English layer over a v1 brief dict."""
    if brief.get("error") or brief.get("private"):
        return {"available": False,
                "plain": "There's nothing to buy here yet — see the explanation above."}
    tech = brief.get("snapshot") or {}
    price = tech.get("price")
    return {
        "available": True,
        "what_company_does": what_company_does(brief.get("ticker", ""),
                                               brief.get("fundamentals")),
        "what_you_buy": what_you_buy(brief.get("ticker", ""), price) if price else None,
        "verdict_plain": verdict_plain(brief.get("signal_label", "mixed"),
                                       brief.get("signal_score"),
                                       brief.get("horizon", "long")),
        "risk": risk_meter(tech.get("volatility_30d_ann_pct"),
                           bool(brief.get("binary_catalyst_profile"))),
        "what_could_go_wrong": what_could_go_wrong(brief),
        "ml_plain": ("Our computer model looked at past price patterns. In honest "
                     "testing it was right about as often as simply guessing "
                     "'stocks usually go up' — so treat its percentage as a weak "
                     "hint, never a prediction. Anyone promising accurate stock "
                     "predictions is trying to sell you something."),
        "glossary_terms": ["ticker", "share", "fractional share", "volatility",
                           "earnings", "market cap"],
    }


# ------------------------------------------------------------- calculator
SCENARIOS = [(-50, "It halves"), (-20, "A rough stretch"),
             (20, "A good stretch"), (100, "It doubles")]


def money_calculator(amount: float, price: float) -> dict:
    if amount is None or price is None or amount <= 0 or price <= 0:
        raise ValueError("amount and price must be positive")
    shares = amount / price
    scenarios = []
    for pct, label in SCENARIOS:
        value = amount * (1 + pct / 100)
        scenarios.append({"change_pct": pct, "label": label,
                          "value": round(value, 2),
                          "gain_loss": round(value - amount, 2)})
    return {
        "amount": round(amount, 2), "price": price,
        "shares": round(shares, 4),
        "whole_shares": int(shares),
        "scenarios": scenarios,
        "guidance": ("Only invest money you could afford to lose without it "
                     "changing your life. A common beginner guardrail: keep any "
                     "single stock under about 5–10% of your total savings, so "
                     "one bad pick can't wreck the plan. The boring core (index "
                     "funds) does the heavy lifting; single stocks are the spice."),
        "note": "Scenarios are arithmetic, not predictions. Real outcomes can be "
                "better or much worse, including losing everything in a single stock.",
    }


def dca_simulator(monthly: float, years: float, annual_return_pct: float) -> dict:
    if monthly is None or years is None or monthly <= 0 or years <= 0:
        raise ValueError("monthly and years must be positive")
    months = int(round(years * 12))
    r = (annual_return_pct or 0) / 100 / 12
    if abs(r) < 1e-12:
        future = monthly * months
    else:
        future = monthly * (((1 + r) ** months - 1) / r) * (1 + r)
    contributed = monthly * months
    return {
        "monthly": monthly, "years": years,
        "assumed_annual_return_pct": annual_return_pct,
        "months": months,
        "total_contributed": round(contributed, 2),
        "hypothetical_value": round(future, 2),
        "hypothetical_growth": round(future - contributed, 2),
        "note": ("Hypothetical illustration only. It assumes a smooth return every "
                 "month, which real markets never do — expect drops along the way, "
                 "sometimes big ones. Past market returns don't guarantee future ones."),
    }


# --------------------------------------------------------------- checklist
CHECKLIST = [
    {"id": "understand", "good_answer": True,
     "question": "Can you explain what this company sells, and who pays them, "
                 "in one sentence?",
     "why": "If you can't explain it, you can't tell a temporary dip from a "
            "dying business — and you'll panic at the first red day."},
    {"id": "timeframe", "good_answer": True,
     "question": "Is this money you won't need for at least 3 years?",
     "why": "Stocks can drop 20%+ and take years to recover. Money with a "
            "deadline needs a safer home."},
    {"id": "emergency_fund", "good_answer": True,
     "question": "Do you have some emergency savings set aside first?",
     "why": "An emergency fund means a car repair never forces you to sell "
            "investments at the worst moment."},
    {"id": "hype", "good_answer": False,
     "question": "Are you buying mainly because it's all over social media "
                 "or everyone is talking about it?",
     "why": "By the time something is everywhere, the easy gains are usually "
            "gone and the hype buyers are the exit liquidity."},
    {"id": "hold_through_drop", "good_answer": True,
     "question": "If it dropped 30% next month, would you hold (or buy more) "
                 "rather than panic-sell?",
     "why": "A 30% drop happens to good stocks too. If you'd sell in fear, "
            "the position is probably too big or too risky for you."},
    {"id": "afford_to_lose", "good_answer": True,
     "question": "Could you lose this entire amount and still be okay?",
     "why": "Single stocks can go to zero. Position size is the one risk "
            "control fully in your hands."},
]


def evaluate_checklist(answers: dict) -> dict:
    """answers: {checklist_id: bool}. Gentle, non-judgmental summary."""
    flags, strengths = [], []
    for item in CHECKLIST:
        if item["id"] not in answers:
            continue
        ok = bool(answers[item["id"]]) == item["good_answer"]
        (strengths if ok else flags).append(
            {"id": item["id"], "question": item["question"], "why": item["why"]})
    answered = len(strengths) + len(flags)
    if answered == 0:
        summary = "Answer the questions and we'll reflect it back — no judgment either way."
    elif not flags:
        summary = ("You've thought this through like an investor, not a gambler. "
                   "That still doesn't make any single stock safe — but you're "
                   "asking the right questions before clicking buy.")
    elif len(flags) <= 2:
        summary = ("Mostly solid, with a couple of things worth pausing on below. "
                   "None of them automatically mean 'don't buy' — they mean "
                   "'understand this risk before you do'.")
    else:
        summary = ("Several red flags here. That doesn't make you bad at this — "
                   "it means this particular buy, at this size, right now, is "
                   "probably ahead of your safety net. The 'Start here' path "
                   "below is built exactly for this moment.")
    return {"answered": answered, "strengths": strengths, "flags": flags,
            "summary": summary,
            "note": "Educational reflection tool, not financial advice."}


SCAM_RED_FLAGS = [
    {"flag": "\"Guaranteed returns\" or \"can't lose\"",
     "why": "No legitimate investment can guarantee returns. The word "
            "'guaranteed' is the single most reliable scam tell."},
    {"flag": "A stranger DMs you a stock/crypto tip",
     "why": "Pump-and-dump schemes recruit strangers to buy so insiders can "
            "sell to them at inflated prices."},
    {"flag": "\"Send 1 coin, get 2 back\" / doubling offers",
     "why": "Always a theft. Nobody doubles strangers' money out of generosity."},
    {"flag": "Urgency: \"act in the next hour or miss out forever\"",
     "why": "Pressure is designed to stop you thinking. Real opportunities "
            "survive a night of sleep and a Google search."},
    {"flag": "Screenshots of huge profits, luxury lifestyle flexing",
     "why": "Screenshots are trivially faked. Legitimate professionals are "
            "boring about returns because compliance makes them be."},
    {"flag": "They ask you to move to WhatsApp/Telegram or pay in gift cards/crypto",
     "why": "Moving off-platform removes the paper trail. Gift cards and "
            "crypto payments are effectively irreversible."},
    {"flag": "Unregistered 'advisors' who can't name their firm or license",
     "why": "Real advisors are registered and verifiable (e.g. FINRA BrokerCheck "
            "in the US). Vagueness here is deliberate."},
]

START_HERE = {
    "headline": "New to all this? Start boring. Boring works.",
    "core_idea": (
        "Forget Wolf of Wall Street. For most people, investing is: open an "
        "account, automatically put in money every month, buy a fund that owns "
        "hundreds of companies at once, and mostly leave it alone for years. "
        "That's it. The excitement is optional and usually expensive."),
    "index_funds": {
        "title": "The default: index funds / ETFs",
        "body": ("An index fund (often bought as an ETF) owns a whole basket — "
                 "for example, an S&P 500 fund holds ~500 large US companies. "
                 "If one company collapses, it's a rounding error. Historically "
                 "the broad US market has returned roughly 10% a year on average "
                 "over long periods, with plenty of scary drops along the way — "
                 "and most professional stock-pickers fail to beat it after fees. "
                 "Well-known examples people research include S&P 500 funds "
                 "(tickers like VOO, SPY, IVV) and total-market funds (like VTI). "
                 "These are examples to learn about, not recommendations — fees, "
                 "taxes, and your situation matter."),
    },
    "single_stocks": {
        "title": "Single stocks: the spice, not the meal",
        "body": ("Buying individual companies can be fun and educational, and "
                 "occasionally very profitable. It's also where beginners lose "
                 "money: one bad earnings report can erase 30% overnight. A "
                 "common pattern is a boring index-fund core with a small slice "
                 "(many people use 5–10%) for individual picks you genuinely "
                 "understand."),
    },
    "how_buying_works": [
        "Open a brokerage account (Fidelity, Schwab, Vanguard, Robinhood, etc.). "
        "You'll verify your identity, like opening a bank account. Many have no "
        "minimum and no trading commissions.",
        "Link your bank and transfer money in. It may take a few days to settle "
        "the first time — that's normal, not a scam.",
        "Search the ticker (the code, like VOO or NVDA). Check the price and "
        "make sure it's the company/fund you actually meant.",
        "Choose how much: a dollar amount (fractional shares) or a number of "
        "shares. Dollar amounts are easier for beginners.",
        "Order type: a market order buys now at the current price — simplest "
        "and usually fine. A limit order only buys at your price or better.",
        "Review and confirm. Then the hardest part: mostly leave it alone. "
        "Checking daily makes normal swings feel like emergencies.",
    ],
    "golden_rules": [
        "Never invest money you'll need within a few years.",
        "Keep an emergency fund in plain savings first.",
        "If you can't explain what a company sells, don't buy it yet.",
        "Diversify: one company should never be able to ruin your year.",
        "Automate small regular buys instead of trying to time the market.",
        "Anyone guaranteeing returns is lying. Full stop.",
    ],
}


def beginner_home() -> dict:
    """Everything the UI needs for the beginner sections."""
    return {"glossary": GLOSSARY, "checklist": CHECKLIST,
            "scam_red_flags": SCAM_RED_FLAGS, "start_here": START_HERE}
