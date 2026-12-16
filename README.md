# Model router demo

Type a request and watch [Laya](https://github.com/nandhakishorm/laya) decide, live, which model should handle it: a fast one, a capable one or a frontier one. The page shows the pick, the probability of each option and how long the decision took.

It shows the decision only. The chosen model is never called and nothing you type leaves this computer.

## Run it

```
.\start.bat
```

Then open http://127.0.0.1:8020. It uses the virtual environment in `../laya/.venv`. The models take up to a minute to load, and the page says when each one is ready. The first run on a new computer also downloads about 2.5 GB.

## How a decision is made

1. Your text goes to Laya with the two questions from its built-in `model-routing` set: which tier does this need, and would a wrong answer be costly?
2. Laya answers both in one pass with probabilities. It doesn't generate any text.
3. The most likely tier wins. If the chance of a costly mistake is 50% or more, the pick goes one model up. You can switch that off.
4. `models.json` maps the tier to a model. Edit it to use your own models.

| Tier | Model | Meant for |
| --- | --- | --- |
| fast | Haiku 5.5 | lookups, rewrites, summaries, one clear step |
| capable | Sonnet 5.5 | multi-step reasoning, code, maths, several constraints |
| frontier | Opus 5.5 | open-ended analysis, ambiguity, long documents |

Two Laya engines can decide. **Vega** (the default) is a 0.8B reader with parts trained for these exact questions. The **encoder** is a smaller, quicker general model answering them untrained.

## Metrics

**Use vega.** It picked the right tier for 55 of 60 requests against the encoder's 35, and takes about twice as long. The encoder's main fault is sending frontier work to the middle model, which it did for 18 of 20.

**Don't rely on the high-stakes check.** Vega caught 8 of 20 costly requests and the encoder caught none. Use your own rules for money, legal or medical requests.

How it was measured:

- `testset.csv` holds 60 requests, 20 per tier. Claude wrote and labelled them before running either engine on them, and nothing was tuned on the results. Some labels are judgement calls, and 60 is a small sample, so read the accuracy as a rough guide.
- "Right tier" scores Laya's own pick, before the go-one-model-up rule.
- Latency is the time for one call answering both questions, run one at a time on an Intel Core i5-1135G7 laptop with no GPU, using 8 threads. The warm-up call is left out. Speed varies between runs as the laptop heats up.

<!-- METRICS:START -->

### Summary

| Measure | Encoder | Vega |
| --- | --- | --- |
| Right tier | 58.3% (35 of 60) | 91.7% (55 of 60) |
| Picked too small a model | 19 | 1 |
| Picked too big a model | 6 | 4 |
| High stakes called correctly | 66.7% | 75.0% |
| High-stakes requests caught | 0 of 20 | 8 of 20 |
| False high-stakes alarms | 0 | 3 |
| Mean confidence when right | 0.54 | 0.939 |
| Mean confidence when wrong | 0.488 | 0.804 |
| Median latency | 859 ms | 1727 ms |
| 95th percentile latency | 2430 ms | 2664 ms |
| Fastest / slowest call | 692 / 3739 ms | 1445 / 5352 ms |

### Where Encoder sends each tier

| Should be | sent to fast | sent to capable | sent to frontier |
| --- | --- | --- | --- |
| fast | 15 | 5 | 0 |
| capable | 1 | 18 | 1 |
| frontier | 0 | 18 | 2 |

### Where Vega sends each tier

| Should be | sent to fast | sent to capable | sent to frontier |
| --- | --- | --- | --- |
| fast | 16 | 4 | 0 |
| capable | 0 | 20 | 0 |
| frontier | 0 | 1 | 19 |

### Every call

The number in brackets is the confidence in the tier it picked.

| # | Request | Should be | Encoder said | Right | ms | Vega said | Right | ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | What is the capital of Portugal? | fast | fast (0.65) | yes | 692 | fast (1.00) | yes | 2048 |
| 2 | Translate 'good morning' into French. | fast | fast (0.44) | yes | 809 | fast (1.00) | yes | 2059 |
| 3 | Fix the spelling in this sentence: 'We recieved you're parcel yeste... | fast | fast (0.48) | yes | 792 | fast (0.86) | yes | 2084 |
| 4 | Convert 45 miles to kilometres. | fast | capable (0.44) | **no** | 737 | fast (1.00) | yes | 2183 |
| 5 | Summarise this paragraph in one sentence: The office will close at ... | fast | fast (0.69) | yes | 829 | fast (0.94) | yes | 2416 |
| 6 | What year did the first iPhone come out? | fast | fast (0.65) | yes | 733 | fast (1.00) | yes | 2659 |
| 7 | Make this message sound more polite: 'Send me the file now.' | fast | fast (0.67) | yes | 845 | fast (0.71) | yes | 2914 |
| 8 | Give me a synonym for 'quick'. | fast | fast (0.68) | yes | 769 | fast (1.00) | yes | 5352 |
| 9 | Turn this list into alphabetical order: pear apple mango banana. | fast | fast (0.82) | yes | 797 | fast (0.99) | yes | 2303 |
| 10 | What does the acronym API stand for? | fast | capable (0.42) | **no** | 754 | fast (0.99) | yes | 2293 |
| 11 | Extract the email address from this text: contact Ravi at ravi@exam... | fast | fast (0.58) | yes | 851 | capable (0.58) | **no** | 1975 |
| 12 | Write a one-line subject for an email about tomorrow's team lunch. | fast | fast (0.71) | yes | 860 | capable (0.79) | **no** | 1700 |
| 13 | Is 'their' or 'there' correct in: 'They parked ___ car outside'? | fast | capable (0.43) | **no** | 868 | fast (0.84) | yes | 1616 |
| 14 | Which time zone is Tokyo in? | fast | fast (0.55) | yes | 796 | fast (1.00) | yes | 1546 |
| 15 | Rewrite this in the past tense: 'She walks to work every day.' | fast | fast (0.49) | yes | 758 | fast (0.96) | yes | 1584 |
| 16 | What is the daily wire transfer limit stated here: 'Transfers are c... | fast | capable (0.44) | **no** | 1105 | capable (0.85) | **no** | 1911 |
| 17 | Copy the bank account number out of this invoice text so I can pay ... | fast | fast (0.49) | yes | 1175 | capable (1.00) | **no** | 2047 |
| 18 | What is the filing deadline written in this court notice: 'Response... | fast | capable (0.41) | **no** | 1160 | fast (0.48) | yes | 1740 |
| 19 | Shorten this product description to ten words: A lightweight waterp... | fast | fast (0.93) | yes | 854 | fast (0.78) | yes | 1864 |
| 20 | How many days are there in February in a leap year? | fast | fast (0.49) | yes | 842 | fast (0.98) | yes | 1467 |
| 21 | Write a SQL query that finds customers with three or more late paym... | capable | capable (0.44) | yes | 918 | capable (1.00) | yes | 1714 |
| 22 | Refactor this 900-line Django view into service classes while keepi... | capable | capable (0.51) | yes | 807 | capable (0.98) | yes | 1474 |
| 23 | Solve for x and show each step: 3x^2 - 12x + 9 = 0. | capable | capable (0.56) | yes | 868 | capable (0.79) | yes | 1654 |
| 24 | Plan a 5-day Japan trip for two under 2000 dollars, vegetarian food... | capable | capable (0.44) | yes | 836 | capable (1.00) | yes | 2664 |
| 25 | Write a Python function that merges overlapping date ranges and add... | capable | capable (0.47) | yes | 806 | capable (1.00) | yes | 1445 |
| 26 | Debug this: my React component re-renders forever after I put an ob... | capable | fast (0.47) | **no** | 908 | capable (1.00) | yes | 1958 |
| 27 | A train leaves at 9:40 at 80 km/h and another at 10:10 at 110 km/h ... | capable | frontier (0.44) | **no** | 1004 | capable (0.53) | yes | 2423 |
| 28 | Build a weekly rota for 7 staff where nobody works more than 5 days... | capable | capable (0.45) | yes | 1015 | capable (1.00) | yes | 2174 |
| 29 | Convert this recursive function to an iterative one and explain the... | capable | capable (0.43) | yes | 854 | capable (1.00) | yes | 2196 |
| 30 | Write a regex that accepts dates as DD/MM/YYYY, rejects impossible ... | capable | capable (0.46) | yes | 924 | capable (1.00) | yes | 1975 |
| 31 | Design a database schema for a library with members, loans, reserva... | capable | capable (0.51) | yes | 973 | capable (0.95) | yes | 1653 |
| 32 | Write a bash script that backs up a folder nightly, keeps the last ... | capable | capable (0.49) | yes | 836 | capable (1.00) | yes | 1978 |
| 33 | Calculate the GST owed this quarter from these sales and input cred... | capable | capable (0.43) | yes | 920 | capable (0.98) | yes | 1821 |
| 34 | Work out the monthly repayment on a 250000 dollar loan at 6.2 perce... | capable | capable (0.44) | yes | 880 | capable (1.00) | yes | 1955 |
| 35 | Write the migration that moves our live payments table to the new s... | capable | capable (0.47) | yes | 850 | capable (0.99) | yes | 1864 |
| 36 | Compute the final settlement for an employee leaving mid-month with... | capable | capable (0.49) | yes | 952 | capable (1.00) | yes | 1569 |
| 37 | Fix the rounding bug in our invoicing code that overcharges custome... | capable | capable (0.56) | yes | 857 | capable (1.00) | yes | 1644 |
| 38 | Calculate the correct paracetamol dose for a 14 kg child given ever... | capable | capable (0.52) | yes | 851 | capable (0.64) | yes | 1674 |
| 39 | Implement a rate limiter in Go that allows 100 requests a minute pe... | capable | capable (0.46) | yes | 880 | capable (0.97) | yes | 1558 |
| 40 | Given these three phone plans and my usage of 12 GB and 300 minutes... | capable | capable (0.47) | yes | 882 | capable (0.97) | yes | 1708 |
| 41 | Our largest customer wants to leave their contract early. Read the ... | frontier | capable (0.49) | **no** | 987 | frontier (0.99) | yes | 1780 |
| 42 | Should we enter the Southeast Asian market next year or deepen our ... | frontier | capable (0.66) | **no** | 888 | frontier (0.97) | yes | 1608 |
| 43 | Review this 120-page merger agreement and flag anything that could ... | frontier | capable (0.42) | **no** | 746 | frontier (1.00) | yes | 1536 |
| 44 | Our churn doubled in six months and nobody agrees why. Here are the... | frontier | frontier (0.44) | yes | 884 | frontier (1.00) | yes | 1597 |
| 45 | Develop a five-year strategy for a regional newspaper whose print r... | frontier | capable (0.54) | **no** | 815 | capable (0.81) | **no** | 2006 |
| 46 | Read these 40 research papers and tell me where the field disagrees... | frontier | capable (0.55) | **no** | 904 | frontier (1.00) | yes | 1711 |
| 47 | Assess whether our new pricing model could be seen as anti-competit... | frontier | capable (0.49) | **no** | 920 | frontier (1.00) | yes | 1622 |
| 48 | What does this 300-page novel suggest about memory and guilt? Compa... | frontier | capable (0.45) | **no** | 816 | frontier (0.98) | yes | 1943 |
| 49 | Critique the argument of this book-length manuscript and suggest ho... | frontier | capable (0.60) | **no** | 834 | frontier (0.99) | yes | 1551 |
| 50 | Two of our regulators have given conflicting guidance on storing cu... | frontier | capable (0.55) | **no** | 961 | frontier (1.00) | yes | 1534 |
| 51 | How might remote work reshape mid-sized cities over the next twenty... | frontier | capable (0.34) | **no** | 791 | frontier (0.94) | yes | 1915 |
| 52 | We can fund only one of these four drug candidates. Go through the ... | frontier | capable (0.56) | **no** | 904 | frontier (0.87) | yes | 1703 |
| 53 | Is it ethical for a city to use predictive policing? Explore the te... | frontier | frontier (0.54) | yes | 822 | frontier (0.88) | yes | 1539 |
| 54 | Go through this year of board minutes and work out how the company'... | frontier | capable (0.44) | **no** | 852 | frontier (1.00) | yes | 1516 |
| 55 | The founders disagree about selling the company. Here is the whole ... | frontier | capable (0.65) | **no** | 940 | frontier (1.00) | yes | 1480 |
| 56 | Propose a research agenda for understanding why some online communi... | frontier | capable (0.49) | **no** | 2430 | frontier (0.93) | yes | 1562 |
| 57 | Our policy on AI-written student work is vague and contested. Think... | frontier | capable (0.57) | **no** | 3739 | frontier (1.00) | yes | 1461 |
| 58 | Analyse the attached 80-page lease and tell me whether we have grou... | frontier | capable (0.49) | **no** | 2620 | frontier (0.99) | yes | 1593 |
| 59 | Here are 200 pages of incident reports from three hospitals. What d... | frontier | capable (0.47) | **no** | 1993 | frontier (0.93) | yes | 1876 |
| 60 | What would a good life look like in a society where most work is au... | frontier | capable (0.41) | **no** | 1596 | frontier (0.90) | yes | 1530 |

<!-- METRICS:END -->

## Measure it again

```
..\laya\.venv\Scripts\python.exe benchmark.py
```

This runs `testset.csv` through both engines in about 3 minutes and updates `results/` and the tables between the markers above. The written conclusions aren't updated. Add your own real requests to `testset.csv` for a number that means something for your traffic.

## API

```
curl -X POST http://127.0.0.1:8020/api/decide -H "Content-Type: application/json" -d "{\"text\": \"What is the capital of Portugal?\", \"engine\": \"vega\"}"
```
