AI Crypto Ecosysteem – Audit, aanbevelingen en masterplan
Opgesteld op 25 november 2026 · Fase: onderzoek, ontwikkeling, backtesting en papertrading · Er zijn geen accounts aangemaakt, niets geïnstalleerd en geen transacties uitgevoerd.
0. Hoe je dit document leest
Bij feiten staat een betrouwbaarheidsmarkering:
• [O] = officiële documentatie of voorwaarden van de aanbieder zelf (geraadpleegd op 25 nov 2026).
• [D] = derde partij, nieuwsbericht, review of marketing van een aanbieder/concurrent. Met voorbehoud lezen.
• [E] = eigen inschatting of algemene vakkennis, hier niet opnieuw online bevestigd.
Scores zijn onderbouwde oordelen op basis van documentatie, geen metingen: ik heb niets uitgeprobeerd. Waar bronnen elkaar tegenspreken zeg ik dat. Niets hier is financieel advies en niets hier belooft winst: een backtest of papertrade bewijst geen toekomstig rendement.
1. Managementsamenvatting
Kernoordeel: het idee (gespecialiseerde agents + papertrading) is haalbaar, maar je huidige platformkeuze is niet optimaal. Van de 7 platformen zijn er slechts 2 echt geschikt als databron voor AI-agents (Nansen, Dune), en die zijn in hun gratis vorm nauwelijks bruikbaar. De sterkste, goedkoopste basis voor fase 1 is een gratis stack met eigen data-opslag, Freqtrade/vectorbt als backtestmotor en een lokaal LLM; betaalde bronnen komen pas wanneer een concrete hypothese ze rechtvaardigt.
De 10 belangrijkste bevindingen:
1.  Dune Free is tegenwoordig view-only [O]. Geen queries uitvoeren en geen API in het gratis plan. Alleen een proefperiode van 7 dagen met 2.500 credits, daarna betaald (Analyst: 4.000 credits/maand voor $75 maandelijks of $65/maand bij jaarbetaling). Oudere gidsen die Dune als gratis API voorstellen, zijn achterhaald.
2.  Nansen heeft een echte API én een officiële MCP-server [O], maar het gratis plan is een speeltuin: 100 startcredits, daarna aanvulling tot 10 credits per dag. Pro kost $49/maand (jaar) of $69 (maand) en geeft slechts 2.000 credits-plafond per maand. Extra credits kosten $10 per 1.000 [O], dus ± $0,01 per basiscall. Een abonnement loont voor API-gebruik nauwelijks; prepaid credits zijn logischer.
3.  TradingView heeft geen publieke data-API [D]. Het enige ondersteunde pad uit TradingView is een webhook-alert (betaald plan, 2FA vereist). Papertrading bestaat er wel, maar je kunt het niet programmatisch aansturen. TradingView kan dus een menselijke controle-tool zijn, geen bron voor je Technische AI en zeker geen Papertrading Operator.
4.  Pump.fun is geen analyseplatform en geen testomgeving, maar een handelsvenue. Er is geen officiële, gedocumenteerde data-API [D, Bitquery]; de voorwaarden (bijgewerkt 16 nov 2026) verbieden bots en scraping tenzij uitdrukkelijk toegestaan [O], eisen 18+ en verbieden VPN-omwegen [O]. Historische memecoindata haal je bij derden of rechtstreeks on-chain.
5.  Memecoin-statistieken zijn ontnuchterend [D]: volgens een CoinGecko-analyse van 18,67 miljoen Pump.fun-tokens stopte 68,67% met handelen op de lanceerdag en bleef slechts 4,55% langer dan 90 dagen actief; de graduatieratio zakte medio 2026 naar ± 0,26%. Een beruchte Solidus Labs-studie classificeerde 98,6% als rug pull of pump-and-dump (door Pump.fun betwist). Elke memecoinsimulatie die dit niet meeneemt (overlevingsbias), is waardeloos.
6.  CoinStats heeft een bruikbare API + MCP-server en een ruim gratis plan (20.000 credits/maand, 2 req/s) [O], maar bijna alle vergelijkende claims komen van CoinStats zelf. Het dekt vooral portfolio/wallet/prijsdata die ook gratis via CoinGecko/Binance kan. Een aparte programmeerbare ‘CoinStats AI’-agent-API heb ik niet kunnen verifiëren.
7.  Kryptex en OKX Wallet horen niet in fase 1–7. Mining op een laptop-GPU levert volgens Kryptex zelf ‘niet veel’ op en botst met antivirus; een hot wallet past niet bij een geautomatiseerd systeem. Beide zijn los te beoordelen en te parkeren.
8.  De 8-agentarchitectuur moet herschikt worden: de Papertrading Operator en de risicolimieten moeten deterministische code zijn, geen LLM. Voorstel: 5 LLM-rollen + 4 deterministische services (hoofdstuk 7).
9.  LLM-backtests zijn besmet door trainingsdata [E]. Een model dat een periode ‘kent’, kan onbewust vooruitkijken. Eerlijke validatie van agents vergt forward papertrading op data ná de kennisgrens van het model, plus een strikte replay-modus zonder toekomstinformatie.
10.  Belgische fiscaliteit speelt later: sinds 1 januari 2026 geldt 10% meerwaardebelasting op financiële activa, crypto inbegrepen [O, FOD Financiën]; voor ‘abnormaal beheer’ blijft 33% bestaan [D]. Frequent memecoin-flippen kan daaronder vallen. Pas relevant bij échte transacties; raadpleeg dan een fiscalist.
2. Platformaudit
Schaal van de score: Functionaliteit 20 · Betrouwbaarheid 20 · Compatibiliteit 20 · Automatisering 15 · Beveiliging 15 · Prijs-kwaliteit 10. Functionaliteit/compatibiliteit zijn beoordeeld voor jouw doel (AI-agents + papertrading), niet in het algemeen.
2.1 Nansen
Onderwerp
Bevinding
Wat bestaat echt
On-chain analytics met gelabelde wallets (Smart Money), token screener, PnL-data, flows, perps- en prediction-market-endpoints; ook historische endpoints voor backtesting. [O: docs.nansen.ai]
Prijzen
Free: 100 startcredits, daarna aanvulling tot 10/dag. Pro: $49/mnd (jaar) of $69/mnd; 2.000 credits bij start, maandelijks aangevuld tot een plafond van 2.000 (geen opbouw). Extra credits: $10 per 1.000; gekochte credits vervallen na 1 jaar. [O] Oudere prijzen ($99/$149/$1.899) zijn achterhaald [D].
Creditkosten per call
1 credit (balans, transacties, dex-trades, OHLCV) · 5 (Smart-Money-netflow/holdings/dex-trades, holders, flow-intelligence-uitbreidingen) · 10 (labels) · 50 (premium labels) · 100/400 (ingebouwde research-agent ‘fast’/‘expert’). Mislukte calls kosten niets. [O]
API / MCP
REST-API ✔. Officiële MCP: 12 read-only curated tools via OAuth voor Claude/ChatGPT/Grok; volledige catalogus (nog 37 tools) via API-key. Elke call verbruikt credits. [O]
Automatisering
CLI (nansen-cli) dekt de volledige API, inclusief alerts en trading [O]. Alerts via Telegram/Discord/Slack [D]. Webhooks/export: niet apart geverifieerd [E].
Pay-per-call
Agents kunnen zonder account betalen per request in USDC (x402) [O]; $0,01 per basiscall [D]. Raadzaam: niet gebruiken in fase 1, want dit vereist een met echt geld gevulde wallet.
Dekking
25 analytics-ecosystemen/37 API-netwerken volgens een review van 18 nov 2026 [D]; een concurrentenpagina noemt 24 via API [D]. Controleer de actuele lijst.
Betrouwbaarheid
Labelkwaliteit is niet onafhankelijk verifieerbaar; reviews zijn documentatiegebaseerd. De Nansen Score is in 2026 stopgezet [O]: het productaanbod beweegt. Herdistributie van MCP-data is aan richtlijnen gebonden [O].
Beveiliging
Goed: OAuth + read-only curated tools. Risico: dezelfde CLI kan wallets aanmaken en trades uitvoeren. Geef agents nooit de CLI of de volledige MCP met trade-rechten.
België/leeftijd
Geen beperking gevonden, ook geen expliciete bevestiging [E]. Controleer de voorwaarden bij registratie.
Alternatieven
Dune (SQL), Bitquery, Birdeye, Arkham (gratis wallet-labels, niet diepgaand onderzocht [E]).
Score: F 17 · B 15 · C 17 · A 13 · S 11 · P 6 = 79/100. Oordeel: Behouden (beperkt): gratis account voor handmatig onderzoek, API alleen via prepaid credits voor één afgebakende vraag. Geen abonnement in fase 1. Zekerheid: gemiddeld (prijs/API hoog, labelkwaliteit laag).
2.2 Dune Analytics
Onderwerp
Bevinding
Wat bestaat echt
Doorzoekbare, gedecodeerde blockchaindata van 100+ chains via DuneSQL; dashboards; API; CLI + agent-skills; officiële MCP-server (12 tools: tabellen zoeken, queries maken/uitvoeren, visualiseren). [O]
Prijzen
Free: view-only (dashboards bekijken; geen queries, geen API, geen credits). Nieuwe accounts krijgen 7 dagen Plus-functies met 2.500 credits totaal. Analyst: $75/mnd of $65/mnd bij jaarbetaling, 4.000 credits, 1 GB opslag. Plus: $399/mnd of $349/mnd (jaar), 25.000 credits, 15 GB. Enterprise op maat. Legacy Premium niet meer beschikbaar. [O]
Kostenmodel
Credits volgen het werkelijke rekenverbruik; je ziet de kost pas ná uitvoering. Je kunt wel een kostenplafond per query en een maandlimiet voor extra credits instellen. API-export: Free/Analyst/Plus verbruiken respectievelijk 20/10/2 credits per MB [O]. Onvoorspelbaar zonder caps.
MCP/CLI
MCP via OAuth of API-key; CLI met JSON-output; skills voor Claude Code, Codex, Cursor e.a. [O]
Geheugenval
Proefperiode: een kaart koppelen zet een reservering op het planbedrag, die bij behoud van het plan wordt geïncasseerd. Zet een herinnering of gebruik het niet. [O]
Memecoins
Dune kan Pump.fun-gerelateerde data bevatten (nieuwsberichten citeren Dune-dashboards [D]), maar historische tick-level data per token is eerder een Bitquery/Birdeye-taak.
België/leeftijd
Geen beperking gevonden [E].
Score: F 19 · B 17 · C 18 · A 12 · S 13 · P 4 = 83/100. Oordeel: Uitstellen (maar sterk voor later). Gebruik de 7-daagse trial eenmalig en gepland: één doelgerichte historische extractie → Parquet → opgeslagen in je eigen database. Zekerheid: hoog op de feiten, gemiddeld op de score.
2.3 CoinStats (AI / API)
Onderwerp
Bevinding
Wat bestaat echt
Portfolio-tracker plus API voor marktdata (100.000+ coins), wallets/transacties (120+ chains), DeFi-posities, nieuws en tokenrisico (Hexens-gedreven), plus MCP-server (mcp.coinstats.app/mcp, 20+ tools). [O, door CoinStats zelf]
Plannen
Free: 20.000 credits/mnd, 2 req/s. Starter $49 (1 mln credits, 30 req/s), Standard $199 (5 mln), Business $999 (80 mln), Enterprise op maat. Basis marktdata kost 1–5 credits, wallet 40–50, DeFi 400; ‘alle netwerken’ vermenigvuldigt met 10. [O]
Beperking
Is een data-API, geen uitvoeringsplatform [O]. Dat is veilig. Aanvullend kan een x402-betaalpad zonder account bestaan [O].
‘CoinStats AI’
Een eigen programmeerbare AI-agent-API heb ik niet gevonden. Verifieer of je de app-assistent bedoelt (handmatig) of de API/MCP (programmeerbaar).
Betrouwbaarheid
Bijna alle vergelijkingen (‘7× goedkoper’, ‘enige API met…’) komen van CoinStats zelf of een eigen blog [D]. Onafhankelijke kwaliteitscontrole van prijzen ontbreekt.
Beveiliging
Alleen-lezen data = laag risico. Koppel nooit exchange-API-sleutels of echte wallets aan de portfolio-functie.
Score: F 13 · B 12 · C 15 · A 12 · S 12 · P 8 = 72/100. Oordeel: Vervangen voor kernmarktdata (door Binance public data + CoinGecko); het gratis plan blijft optioneel als kruiscontrole en voor token-risico. Zekerheid: gemiddeld-laag (weinig onafhankelijke bronnen).
2.4 TradingView
Onderwerp
Bevinding
Wat bestaat echt
Topcharting, Pine Script-indicatoren/strategieën, alerts, community-scripts. Papertrading en chart-trading zitten op alle plannen [D].
Wat bestaat NIET
Geen publieke API om koersen, indicatorwaarden of Pine-uitvoer op te halen [D]. CSV-export van geladen grafiekdata is handmatig, per plan beperkt (5.000 bars Basic tot 40.000 Ultimate) [D]. De bibliotheek ‘Lightweight Charts’ is open-source (vermeldingsplicht) en tekent grafieken met je eigen data.
Prijzen (okt 2026) [D]
Basic gratis · Essential $14,95 (jaar $12,95) · Plus $34,95 (jaar $29,95) · Premium $69,95 (jaar $59,95) · Ultimate $239,95 (jaar $199,95). Webhooks vanaf Essential volgens recente bron; oudere bronnen zeggen Plus. Controleer vóór aankoop. Deep Backtesting alleen Premium/Ultimate.
Automatisering
Alleen webhook-alerts naar buiten (2FA verplicht, betaald plan) [D]. Geen terugkanaal.
Scraping
Het UI automatiseren of scrapen is een omweg die ik niet adviseer: dit botst vrijwel zeker met de gebruiksvoorwaarden [E] en is fragiel.
Papertrading als engine?
Nee: niet aan te sturen vanuit code, geen eigen logging-API, beperkt tot wat de UI toont.
Score: F 18 · B 17 · C 8 · A 8 · S 13 · P 7 = 71/100. Oordeel: Behouden als visuele, menselijke controle (gratis Basic volstaat), niet als agentbron. De Technische AI rekent indicatoren zelf (pandas-ta of TA-Lib) op je eigen data. Zekerheid: gemiddeld-hoog.
2.5 Pump.fun
Onderwerp
Bevinding
Wat het is
Solana-launchpad voor memecoins met bonding curve; nu ook perps, ‘packs’ en prediction markets via derden [O].
Voorwaarden (16 nov 2026) [O]
18+ én meerderjarig in je rechtsgebied; verboden rechtsgebieden (definitie in sectie 32, die ik niet heb gelezen); bots, crawlers en automatische toegang alleen als uitdrukkelijk toegestaan; VPN/geolocatie-omwegen verboden; platformfee op elke transactie; aansprakelijkheid vrijwel uitgesloten; conditionele orders kunnen door slippage/MEV afwijken. Het Verenigd Koninkrijk is geblokkeerd na een FCA-waarschuwing [D].
Data
Pump.fun heeft geen gedocumenteerde, ondersteunde data-API; alleen programmadocumentatie/IDL’s op GitHub [D, Bitquery]. Historische data: Bitquery (GraphQL/streams, Parquet-exports in de Data Store, met gratis sample), Birdeye, Helius, Dune, GeckoTerminal.
Kwaliteitssignalen [D]
68,67% van 18,67 mln tokens stopt op lanceerdag, 80,37% binnen 48 u, 4,55% leeft > 90 dagen (CoinGecko). Graduatie ± 0,26% (The Block, juni 2026). Een steekproef van 215 nieuwe tokens toonde bots in ± 1 op 4 lanceringen (DEXTools, kleine steekproef). Solidus: 98,6% rug/pump-and-dump, door Pump.fun betwist.
België
Niet genoemd in wat ik kon lezen, maar niet bevestigd [E]. Pump.fun kan op basis van IP blokkeren.
Beveiliging
Token-namen, beschrijvingen en livestream-chat zijn onbetrouwbare, door gebruikers gemaakte tekst en dus een prompt-injectievector voor je agents.
Score: F 8 · B 4 · C 8 · A 5 · S 5 · P 7 = 37/100. Oordeel: Uitstellen als handelsvenue (er is geen papermodus; elke test = echt geld). Behouden als passieve on-chain databron via derden en als onderzoeksobject voor een gesimuleerde ‘shadow mode’. Zekerheid: hoog over de richting.
2.6 Kryptex (mining, apart beoordeeld)
Onderwerp
Bevinding
Wat bestaat
Windows-miner met automatische algoritmekeuze en uitbetaling (o.a. in BTC); v5 is een volledige herschrijving van april 2026 [D].
Rendement
Kryptex zelf: een laptop levert ‘niet veel’ op [O]. Een exchange-blog geeft ± $0,30–0,80/dag voor een RTX 4060 vóór stroom [D], onbevestigd en waarschijnlijk optimistisch; reken met lagere cijfers. Elektriciteit buiten beschouwing, zoals gevraagd.
Technische belasting
Continue, bijna volledige GPU-belasting: warmte, ventilatorlawaai en slijtage op een gamelaptop, én het concurreert met je LLM/backtests voor dezelfde 8 GB VRAM. Dat maakt mining op dit toestel onverenigbaar met dagelijks onderzoek.
Beveiliging
Antivirus markeert miners standaard; Kryptex vraagt uitzonderingen toe te voegen [O/D]. Een uitzondering op je ontwikkelmachine verlaagt je beveiliging: dit is exact het soort omweg die je onderzoeksmachine niet nodig heeft.
Reputatie
Gemengde Trustpilot-reviews met zowel tevreden als ‘scam’-meldingen, o.a. over uitbetaalverlies door koersbeweging [D].
Compatibiliteit
Geen koppeling met enig ander onderdeel.
Score: F 9 · B 10 · C 2 · A 3 · S 6 · P 3 = 33/100. Oordeel: Verwijderen uit het plan (niet slechts uitstellen). Zekerheid: hoog.
2.7 OKX Wallet (apart beoordeeld)
Onderwerp
Bevinding
Wat het is
Non-custodial multichain-wallet (extensie/app); geen verplichte KYC; sleutels lokaal; OKX kan ze niet herstellen [O].
Beschikbaarheid
Beschikbaar in België sinds nov 2024 via Okcoin Europe (Malta, MFSA) met ‘non-rejection’-status zonder Belgische vergunning [D]; uitgebreid naar de EER in aug 2025 [D]. Beschikbaarheid varieert per rechtsgebied [O].
Beveiliging
Gepubliceerde CertiK- en SlowMist-audits (SlowMist april 2026: geen sleutellek) en een bug-bounty [D]. Gedeeltelijk open source.
Reputatie
Review noemt een $505 mln schikking met het Amerikaanse DOJ en een aggregator die ± $100 mln Bybit-buit zou hebben witgewassen, plus Europese MiCA-controle [D]. Het bedrijf achter de software telt mee.
Munten
De ondersteunde-ketenlijst die ik zag noemt BTC, ETH, SOL, BNB-keten e.a., maar DOGE niet [D]. Verifieer vóór gebruik.
Rol in je plan
Nul in fase 1–7: papertrading heeft geen wallet nodig. Een software-hotwallet op de machine met je agents is een onnodig aanvalsoppervlak.
Score: F 13 · B 12 · C 6 · A 7 · S 11 · P 8 = 57/100. Oordeel: Uitstellen. Als echte transacties ooit aan de orde komen: vergelijk met een hardwarewallet plus een aparte, kleine dedicated wallet, en houd die buiten de agent-omgeving. Zekerheid: gemiddeld.
2.8 Scoreoverzicht
Platform
F/20
B/20
C/20
A/15
S/15
P/10
Totaal
Oordeel
Zekerheid
Dune
19
17
18
12
13
4
83
Uitstellen
gemiddeld
Nansen
17
15
17
13
11
6
79
Behouden (beperkt)
gemiddeld
CoinStats
13
12
15
12
12
8
72
Vervangen
gemiddeld-laag
TradingView
18
17
8
8
13
7
71
Behouden (menselijk)
gemiddeld-hoog
OKX Wallet
13
12
6
7
11
8
57
Uitstellen
gemiddeld
Pump.fun
8
4
8
5
5
7
37
Uitstellen / data via derden
hoog
Kryptex
9
10
2
3
6
3
33
Verwijderen
hoog
Lees de volgorde met zorg: Dune scoort hoog op techniek maar is in jouw situatie financieel het minst toegankelijk, vandaar ‘uitstellen’ ondanks de hoogste score.
3. Compatibiliteitsonderzoek
Vullen Nansen, CoinStats en Dune elkaar aan? Gedeeltelijk, en ze overlappen meer dan je denkt. Nansen = gelabelde wallets/‘slim geld’ (kant-en-klare interpretatie). Dune = ruwe/gedecodeerde data + je eigen SQL (maximale flexibiliteit). CoinStats = portfolio/prijs/wallet-saldi, geen forensiek. Voor Blockchain AI en Data AI is het verschil: Nansen levert antwoorden, Dune levert tabellen. CoinStats voegt weinig toe dat CoinGecko/Binance gratis niet ook levert.
Zijn de gegevens geschikt voor AI-agents? Ja voor Nansen (MCP, credits per call) en Dune (MCP, CLI, JSON) [O]; ja voor CoinStats (MCP) [O]; nee voor TradingView (geen API) en niet officieel voor Pump.fun. Agents mogen de data pas via een eigen, gecachete, schema-gevalideerde laag zien, niet rechtstreeks via MCP (kostenbeheersing, herhaalbaarheid, bescherming tegen prompt-injectie).
TradingView als technische bron én papertradingomgeving? Bron: nee (geen API). Papertrading: bestaat voor mensen, maar niet automatiseerbaar. Daarom bouw je een eigen papertradingengine (hoofdstuk 10).
Openbare historische memecoingegevens voor simulaties? Ja, maar met kanttekeningen:
• Gratis: GeckoTerminal (30 calls/min, OHLCV per pool, nog Beta) [O]; DexScreener (300 req/min op pair/token-endpoints, geen OHLCV of tradefeed) [D]; Solana-RPC (ruw, zelf indexeren).
• Betaald/deels gratis: Bitquery (Parquet-exports per bonding-curve-trade, creaties, migraties; gratis sample) [D]; Birdeye (gratis tier, historische diepte beperkt) [D].
• Valkuilen: overlevingsbias (dode tokens verdwijnen uit lijsten), pool-ID’s wisselen na graduatie (Raydium/PumpSwap), geen zichtbaar MEV/sandwich, onbetrouwbare tijdstempels bij hoge belasting.
Technische beperkingen bij gegevensuitwisseling: rate limits (GeckoTerminal 30/min; CoinGecko keyless ± 10–30/min [O]); kredietmodellen (Nansen/Dune/CoinStats); licentievoorwaarden tegen herdistributie (Nansen MCP) [O]; geen webhooks terug naar TradingView; onverwachte schema-wijzigingen (Nansen Score stopgezet). Oplossing: eigen opslaglaag + adapters + contracttests.
Is een centraal dashboard zinvol? Ja, maar klein beginnen: één read-only dashboard op je eigen database (portfolio papertrades, datakwaliteit, agentbeslissingen, kosten). Je bestaande PaperLab-module (SQLite-watchlist, REST-API, read-only MCP) gebruikt al hetzelfde patroon en kan als stijl- en architectuurvoorbeeld of zelfs hergebruikte basis dienen voor de crypto-marktdata-service.
Lokaal of cloud?
• Lokaal (laptop): ontwikkeling, backtests, een 8B-model in Q4-kwantisering (± 5 GB VRAM, zodat er ruimte blijft) [D], DuckDB/Parquet-analyse.
• Cloud (kleine VPS): 24/7 dataverzamelaars, forward papertrading, read-only dashboard. Een laptop slaapt, oververhit en verliest netwerk.
• Nooit samen op één machine: mining, wallets, agents met netwerktoegang.
Welke onderdelen hebben geen koppeling nodig? TradingView (alleen visueel), Kryptex (verwijderd), OKX Wallet (uitgesteld), Pump.fun-UI (alleen lezen/kijken). Het systeem is robuuster met minder koppelingen.
4. Betere alternatieven per categorie
Voorkeur: betrouwbaar, gratis of goedkoop, vergeleken op concrete eigenschappen.
Categorie
Aanbevolen alternatief of aanvulling
Waarom (concreet)
Kanttekening
Historische marktdata BTC/ETH/SOL/DOGE
Binance public data (data.binance.vision, officiële downloadscripts voor klines/trades) [D] en CoinGecko (keyless of gratis demo-sleutel) [O]
Gratis, bulk, reproduceerbaar, geen rate-limitproblemen bij bulkdownload
Eén exchange ≠ ‘de’ markt; aggregated trades kunnen licht afwijken, valideer tegen een tweede bron [D]
Backtesting (CEX-paren)
Freqtrade (gratis, open source, Python): backtesting, dry-run, en de commando’s lookahead-analysis en recursive-analysis die precies jouw overoptimalisatierisico adresseren [O]. Recent release 2026.8. Alternatieven: vectorbt, backtesting.py, NautilusTrader [E]
Eigen ingebouwde controle op vooruitkijkbias; SQLite-persistentie; dry-run zonder geld
Gemaakt voor exchange-paren, niet voor Pump.fun-bonding-curves → daarvoor een eigen simulator
Papertrading
Eigen deterministische engine + ledger (hoofdstuk 10); Freqtrade dry-run als referentie voor majors
Volledige controle over fees, slippage, latency, logging; TradingView-papertrading is niet programmeerbaar
Je bouwt het zelf; test het zwaar
AI-agentcoördinatie
LangGraph (gebruikt door TradingAgents; ondersteunt checkpoint/hervatting) of een kale Python-orchestrator met Pydantic-schema’s [D/O repo]
Checkpoints, herhaalbare runs, typed outputs
Frameworks veranderen snel; houd de agentlaag dun en vervangbaar
Referentiearchitectuur
TradingAgents (UCLA/Tauric): analisten, bull/bear-debat, trader, risicoteam, beslissingslog, ondersteunt lokale modellen via Ollama, v0.2.4 (apr 2026) [D/O repo, arXiv 2412.20138]
Goed studieobject voor rolverdeling en debatpatroon
Zelf bestemd voor onderzoek; paper noemt geen slippage; resultaten op een kleine aandelenset en korte periode, niet op memecoins; niet als bewijs van winstgevendheid lezen
Blockchainanalyse
Dune (SQL), Nansen (labels), Bitquery (Solana-streams en Parquet-exports) [D], Arkham [E]
Combineer interpretatie (Nansen) met ruwe data (Dune/Bitquery)
Kost/credits; beoordeel per hypothese
Memecoinonderzoek
GeckoTerminal (30/min, OHLCV per pool) [O], DexScreener (300/min, geen OHLCV) [D], Bitquery-sample, Birdeye [D]
Gratis vertrekpunt voor shadow mode
Overlevingsbias, pool-wissels na graduatie
Scamdetectie / tokenveiligheid
RugCheck (Solana-risicoscore; gratis API cachet rapporten, betaald voor verse data) [D], GoPlus Security (token- en kwaadaardig-adres-API; Solana in beta) [O], CoinStats Token Risks (Hexens) [O]
Combineer minstens twee bronnen; geen enkele is een garantie
Let op nep-sites: bij mijn zoekopdracht dook een repository op die als ‘download RugCheck’ aanbood. Gebruik alleen de API’s via de officiële domeinen, installeer geen ‘downloads’
Marktsentiment
Alternative.me Fear & Greed (gratis, geen sleutel) [D]; nieuws-feeds met sleutel (o.a. CryptoPanic gratis tier, limiet niet bevestigd) [D]; LunarCrush/Santiment [E, niet onderzocht]
Goedkoop, historisch beschikbaar voor backtests
Sentiment is ruis; weeg laag en meet de bijdrage (ablatie)
Miningsoftware
Geen. Als je dit ooit hervat: NiceHash/pools [D] vergelijken, op een aparte machine
Laptop-mining is economisch en technisch zwak
Zie 2.6
Cryptowallets (later)
Hardwarewallet + aparte kleine dedicated wallet; Phantom/Rabby als software-optie [E]
Scheiding van sleutels en agent-omgeving
Niet in scope nu
Centraal dashboard
Streamlit of Grafana op je eigen DB; of hergebruik je PaperLab-UI-patroon
Snel, lokaal, read-only
Geen schrijfrechten naar de engine
Opslag
DuckDB + Parquet (analyse), SQLite (state; zoals Freqtrade/PaperLab), PostgreSQL/TimescaleDB zodra meerdere writers in de cloud
Eenvoudig starten, geen serverkosten
Migratiepad vooraf bedenken
5. Kostenonderzoek
Prijzen op 25 nov 2026 uit de bronnen in hoofdstuk 2. Elektriciteit is buiten beschouwing gelaten (mining valt weg, zoals gevraagd).
5.1 Kostenposten
Post
Gratis
Betaald (bedragen)
Limieten
Nansen
Free: 100 startcredits, daarna ≤ 10/dag
Pro $49 (jaar) / $69; credits $10 per 1.000 [O]
Pro: plafond 2.000 incl. credits per maand; x402: ± $0,01/basiscall [D]
Dune
View-only; trial 7 dagen/2.500 credits
Analyst $65–75; Plus $349–399 [O]
Credits per rekenverbruik; export 2–20 credits/MB; opslag 1–15 GB
CoinStats API
Free 20.000 credits/mnd, 2 req/s
Starter $49; Standard $199; Business $999 [O]
Wallet 40–50 credits per call; DeFi 400
TradingView
Basic
Essential $12,95–14,95; Plus $29,95–34,95; Premium $59,95–69,95 [D]
Alerts: 20/100/400 per plan [D]
Pump.fun
Toegang gratis; platformfee per transactie [O]
n.v.t. (geen papermodus)
Geen officiële data-API
Marktdata gratis
Binance public data, CoinGecko, GeckoTerminal (30/min), DexScreener (300/min)
CoinGecko-betaalplannen vanaf $129 voor hogere limiet [D]
Rate limits
Tokenveiligheid
RugCheck free/GoPlus free
RugCheck betaald voor verse rapporten/streams [D]
Gecachete rapporten
AI-modelkosten
Lokaal LLM (8B Q4, ± 5 GB VRAM) [D]
Cloud-LLM: tarief per miljoen tokens nog opzoeken bij aankoop; budgetplafond instellen
Eigen schatting: verbruik = rollen × cycli/dag × tokens per cyclus
Cloud
Laptop volstaat in fase 1–3
Kleine VPS voor 24/7: ± €5–15/mnd [E]
Geen GPU nodig
Eenmalig
—
Optioneel externe SSD/backup [E]
—
Mining/wallet
Niet van toepassing in fase 1–7
—
—
5.2 Drie configuraties
Onderdeel
1. Volledig gratis
2. Beste prijs-kwaliteit
3. Meest uitgebreid
Majors-data
Binance + CoinGecko
idem
+ CoinGecko betaald/CoinStats Standard
Memecoin-data
GeckoTerminal + DexScreener (+ Bitquery-sample)
+ gerichte Bitquery Data Store-aankoop (op aanvraag)
Bitquery/Birdeye betaald
On-chain intelligentie
Nansen Free (handmatig)
Nansen prepaid credits ($10–30/mnd); Dune-trial éénmalig
Nansen Pro + extra credits; Dune Plus
Tokenveiligheid
RugCheck free + GoPlus free
idem
+ RugCheck betaald
Sentiment
Fear & Greed + gratis feeds
idem
+ betaald sentimentplatform
Charting
TradingView Basic
TradingView Essential (optioneel)
Premium
Backtest/paper
Freqtrade + eigen engine
idem
idem + meer cloud-rekenkracht
LLM
Lokaal 8B Q4
Lokaal + cloud-LLM met budgetplafond €10–30
Cloud-LLM ruim (± $50–150 [E])
Hosting
Laptop
Kleine VPS €5–15
VPS €20–50
Totaal per maand
$0
± $40–90 (zonder Dune-abonnement; met Dune Analyst ± $105–165)
± $800–1.000
De totalen zijn mijn optelling van de vermelde prijzen; cloudkosten en LLM-budget zijn aannames [E]. Configuratie 3 is voor dit stadium onnodig duur: je zou betalen voor data die je nog niet kunt benutten.
5.3 Technische belasting van de hardware
RTX 4060 Laptop, 8 GB VRAM: een 8B-model in Q4 past met ruimte voor context, maar niet naast een zware andere GPU-taak. Draai LLM-taken sequentieel, begrens de contextlengte (bijvoorbeeld 4k–8k), plan zware backtests op de CPU, en laat nooit tegelijk een miner of game draaien. Mining zou de GPU continu verzadigen en de enige machine blokkeren waarop je ontwikkelt.
6. Beveiliging en betrouwbaarheid
6.1 Risicomatrix
Risico
Waarom relevant
Maatregel
Schadelijke miningsoftware
Miners worden vaak als malware verspreid; antivirus-uitzonderingen verzwakken je machine
Geen mining; geen AV-uitzonderingen op de onderzoeksmachine
Frauduleuze platformen/phishing
Nepdownloads en lookalike-domeinen (bijvoorbeeld nep-‘RugCheck’-repo’s)
Alleen officiële domeinen uit de documentatie; geen installers van zoekresultaten; versies vastzetten
Onbetrouwbare tokens
Zie 2.5 statistieken
Harde filters vóór elke simulatie (liquiditeit, holderconcentratie, mint/freeze-autoriteit, ≥ 2 veiligheidsbronnen)
Koersmanipulatie
Wash trading, bots bij lanceringen, pump-and-dump zijn zelfs verboden in de voorwaarden [O]
Negeer volume zonder unieke kopers; modelleer vertraging en slippage
Walletbeveiliging
Hot wallets zijn het grootste verliesrisico
Geen wallets in de onderzoeksomgeving
API-keybeveiliging
Sleutels in code/logs lekken
Zie 6.2
AI-hallucinaties
LLM kan getallen/feiten verzinnen
Verplichte bronverwijzing per bewering (record-ID uit de DB); verifiërende code vergelijkt getallen; ‘geen data → geen claim’
Prompt-injectie
Tokennamen, tweets, nieuws, livestream-chat zijn vijandige invoer
Untrusted-tekst in een aparte, tool-loze context; nooit in dezelfde agent als tools
Verouderde data
Stale prijs = verkeerde beslissing
Versheids-SLA per bron; stale → Risk Engine blokkeert
Tegenstrijdige analyses
Meerdere agents, meerdere bronnen
Disagreement-protocol: registreren, laten beslissen door regels, niet door de meest overtuigende tekst
Overoptimalisatie
Veel parameters × weinig data
Train/validatie/test, walk-forward, telling van alle geteste varianten, gecorrigeerd voor meervoudig testen [E], Freqtrade lookahead-analysis
Onrealistische rendementen
Fees, slippage, MEV, latency, liquiditeit worden vergeten
Realistische kostenmodellen, positie-cap als % van liquiditeit, plausibiliteitsplafond (zie 11.3)
Supply chain
curl | sh-installers; pakketten van derden
Dune toont zelf een curl ... | sh-installatie die ook je API-sleutel configureert [O]: lees het script eerst of werk via een container/vergrendelde pakketinstallatie; Nansen-CLI bevat wallet/trade-functies, dus liever REST/read-only MCP
Datalicentie
Nansen beperkt herdistributie [O]
Data blijft intern; geen publieke publicatie van ruwe data
Wet/fiscaal (later)
BE: 10%/33% [O/D], DAC8-uitwisseling [D]
Fiscalist vóór echte transacties
6.2 Ontwerp: agents hebben nooit sleutels, zinnen of transactierechten
Principe: ‘capability by absence’, dus niet alleen verbieden maar technisch onmogelijk maken.
1.  Zone A – Onderzoekssandbox (Docker/WSL2, geen wallet-software, uitgaand verkeer alleen naar een allowlist: databronnen en het LLM-endpoint).
2.  Zone B – Data Gateway met de read-only API-sleutels (Windows Credential Manager of een secrets-manager; nooit in git of prompts). Agents roepen alleen getypeerde functies aan (‘geef OHLCV voor X’), de gateway voegt de sleutel toe. Sleutels hebben een creditplafond (Dune: kosten- en maandlimiet; Nansen: alleen kleine prepaid blokken).
3.  Zone C – Paper Engine (deterministisch, append-only ledger). Geen netwerk behalve de prijsfeed.
4.  Geen signeercode in de repository: de afhankelijkheden voor het signeren van Solana-/Ethereum-transacties en de ‘create_order’-functies van exchange-bibliotheken staan niet in de lockfile; een CI-test faalt zodra ze opduiken. Er bestaat dan simpelweg geen codepad om iets te tekenen of te verzenden.
5.  Tool-allowlist per agent, read-only MCP, geen shell/bestandsschrijfrechten voor agents buiten hun werkmap.
6.  Kill switch (één vlag die alle cycli stopt) en budgetgovernor (max tokens/credits per dag).
7.  Poort naar echt geld bestaat niet in dit project. Een toekomstige live-fase is een apart project met menselijke goedkeuring per order, eigen sleutels op een ander toestel en een eigen audit.
8.  Geheimenscan (gitleaks of vergelijkbaar) als pre-commit en in CI.
7. Beoordeling van de 8-agentarchitectuur
Jouw agent
Oordeel
Reden
1. Chief Trader AI
Behouden, hernoemen tot Orchestrator
Schrijft een gestructureerde hypothese (JSON) met bewijs-ID’s. Heeft nooit orderrechten.
2. Blockchain AI + 4. Data AI + 3. Crypto AI
Samenvoegen tot On-chain & Research Analyst
Dezelfde bronnen (Nansen/Dune/CoinStats), dubbele kosten en tegenstrijdige verhalen; één rol met twee modi (live/historisch) is goedkoper en consistenter
5. Technische AI
Grotendeels vervangen door code
Indicatoren en signalen zijn deterministisch rekenwerk (Feature & Signal Service). LLM’s zijn onbetrouwbaar in rekenen [E]; laat de LLM hooguit het regime duiden
6. Sentiment AI
Behouden, uitbreiden tot Market & Sentiment Analyst
Neemt projectnieuws over; verplicht bronkwaliteit en hype/misleiding-vlaggen; laag gewicht
7. Risk Management AI
Splitsen
Risk Engine (code, harde limieten, datum/versheid, tokenveiligheid, vetorecht) + Risk Red-Team (LLM die verhalen aanvalt en tegenstrijdigheden zoekt). Een LLM mag een veto nooit opheffen
8. Papertrading Operator
Geen agent: wordt code
Boekhoudfouten door een LLM bederven al je prestatiemetingen. Paper Engine + Ledger zijn deterministisch en getest
Ontbrekend: (a) een Data Gateway/Ingestion (geen LLM), (b) een Evaluator/Skeptic die backtests aanvalt (lookahead, survivorship, overfitting) en na elke trade een post-mortem schrijft, (c) een budget/beleidsgovernor, (d) een beslissingslog/geheugen (TradingAgents heeft dit ook [O repo]), (e) een scheduler.
Voorstel: 5 LLM-rollen + 4 deterministische services
• LLM: Orchestrator · On-chain & Research Analyst · Market & Sentiment Analyst · Risk Red-Team · Evaluator/Skeptic.
• Code: Data Gateway & Store · Feature & Signal Service · Risk Engine · Paper Engine + Backtester + Reporter.
Bouw ze niet allemaal tegelijk. Begin met een deterministische baseline (zonder LLM) en voeg per keer één agent toe. Meet via ablatie of die agent de resultaten of de besluitkwaliteit echt verbetert. Multi-agentdebat kost veel tokens; zonder ablatie weet je niet of het iets oplevert.
8. Eindoordeel per onderdeel
Onderdeel
Oordeel
Zekerheid
TradingView
Behouden (menselijke visuele controle, gratis Basic)
gemiddeld-hoog
Nansen
Behouden (beperkt, prepaid, read-only)
gemiddeld
Eigen datalaag + Binance public data + CoinGecko + GeckoTerminal + RugCheck/GoPlus + Freqtrade
Aanvullen (kern van fase 1–3)
hoog
CoinStats
Vervangen voor marktdata; optioneel gratis kruiscontrole
gemiddeld-laag
Dune
Uitstellen; gerichte trial later
gemiddeld
Pump.fun
Uitstellen als venue; behouden als databron via derden
hoog
OKX Wallet
Uitstellen
gemiddeld
Kryptex
Verwijderen
hoog
8-agentarchitectuur
Herschikken (5 LLM + 4 code)
gemiddeld-hoog
9. Concrete verbetervoorstellen
1.  Start met majors (BTC/ETH/SOL/DOGE), niet met memecoins: schone data, bewezen tooling, geen overlevingsprobleem.
2.  Bouw eerst een deterministische baseline en vergelijk elke LLM-toevoeging ertegen (buy-and-hold, eenvoudige trendregel, willekeurige instap).
3.  Maak de Paper Engine en Risk Engine code, met unit-tests, vóór je een agent aansluit.
4.  Laat agents alleen een gecachete, getypeerde datalaag zien; geen directe MCP-toegang naar betaalde bronnen.
5.  Betaal per vraag (prepaid credits) in plaats van abonnementen tot een hypothese het rechtvaardigt.
6.  Gebruik geen x402-pay-per-call in de onderzoeksfase: het vereist een gefinancierde wallet.
7.  Meet agentkosten, latency en kwaliteit per cyclus; zet harde dagbudgetten.
8.  Evalueer agents op forward data ná de kennisgrens van het model; behandel historische replays als besmet (hoofdstuk 1, punt 9).
9.  Modelleer bij memecoins altijd fees, slippage, vertraging, MEV en liquiditeitslimieten; neem dode tokens mee.
10.  Houd alles lokaal tot de baseline werkt; verhuis daarna alleen de dataverzamelaars en de forward-papertrading naar een kleine VPS.
11.  Noteer elke handmatige keuze in een beslissingslog; dit maakt latere evaluatie mogelijk.
12.  Parkeer mining en wallets expliciet; herzie ze pas na een formele beslispoort.
10. Definitief technisch masterplan
10.1 Definitieve platformselectie
Rol
Keuze
Status
Marktdata majors
Binance public data (bulk) + CoinGecko (kruiscontrole/live)
Nieuw, kern
Memecoin-data (fase 6)
GeckoTerminal + DexScreener; Bitquery-sample, aankoop pas na bewezen nut
Nieuw
On-chain intelligentie
Nansen Free (handmatig) + prepaid credits per hypothese; Dune-trial later
Behouden (beperkt) / uitgesteld
Tokenveiligheid
RugCheck + GoPlus (minstens 2 bronnen)
Nieuw
Sentiment
Fear & Greed + beperkte nieuws-feed
Nieuw
Charting
TradingView Basic, menselijk gebruik
Behouden
Backtesting
Freqtrade (majors) + eigen simulator (memecoins)
Nieuw
Papertrading
Eigen Paper Engine
Nieuw
Orkestratie
LangGraph of kale Python-orchestrator
Nieuw
Opslag
DuckDB + Parquet, SQLite (state/ledger); later PostgreSQL
Nieuw
Dashboard
Streamlit, read-only (of hergebruik PaperLab-patroon)
Nieuw
Geparkeerd/geschrapt
Kryptex (geschrapt), OKX Wallet (uitgesteld), Pump.fun als venue (uitgesteld), CoinStats (vervangen, optioneel)
—
10.2 Systeemarchitectuur
  Externe bronnen            ZONE B – DATA GATEWAY (bevat de API-sleutels)
  Binance public data  ───▶  schema-validatie · caching · rate limits ·
  CoinGecko            ───▶  versheidscontrole · licentie-tags
  GeckoTerminal/DexScr ───▶                 │ genormaliseerd, UTC
  RugCheck / GoPlus    ───▶                 ▼
  Nansen / Dune (prepaid)▶   DATA STORE: Parquet + DuckDB, SQLite (state, ledger)
  Nieuws / Fear&Greed  ───▶      │               │                 │
                                ▼               ▼                 ▼
                      FEATURE & SIGNAL     BACKTESTER        DASHBOARD (read-only)
                      (indicatoren, regels) (Freqtrade/sim)
                                │               │
  ZONE A – AGENTS (LLM, geen sleutels, tool-allowlist, geen netwerk buiten allowlist)
  ┌──────────────────────────────────────────────────────────┐
  │ Orchestrator ◀─ On-chain & Research ◀─ Market & Sentiment          │
  │      ◀─ Risk Red-Team ◀─ Evaluator/Skeptic                        │
  └──────────────────────────────────────────────────────────┘
                     │ gestructureerde hypothese (JSON + bewijs-ID’s)
                     ▼
           RISK ENGINE (code, veto) ──▶ ZONE C – PAPER ENGINE + LEDGER (virtueel)

  GEEN verbinding met wallets, exchange-accounts, sleutels of signeercode
10.3 Datastromen
1.  Ingest: scheduler → Data Gateway → raw (onveranderlijk, met hash en tijdstip) → gevalideerd en genormaliseerd → store.
2.  Features: Feature & Signal Service berekent indicatoren/regels deterministisch en versioneert ze.
3.  Agents: lezen alleen via getypeerde queries; elke bewering verwijst naar record-ID’s.
4.  Hypothese → Risk Engine → Paper Engine: alleen goedgekeurde hypotheses leiden tot virtuele orders.
5.  Ledger → Evaluator → rapport: post-mortem per trade, wekelijkse evaluatie.
6.  Dashboard: leest alleen, schrijft nooit.
Versheidsnormen (voorstel): minuutdata ≤ 2 min oud, uurdata ≤ 10 min, tokenveiligheidssnapshot ≤ 15 min bij memecoins. Oudere data = het signaal wordt geblokkeerd.
10.4 Taakverdeling
Rol
Input
Output
Mag NIET
Orchestrator (LLM)
Samenvattingen van analisten, features
Hypothese (JSON), prioriteit, motivatie met bewijs-ID’s
Orders plaatsen, sleutels zien, tools buiten allowlist
On-chain & Research Analyst (LLM)
Gecachete on-chain data, tokenveiligheid, projectinfo
Gestructureerde bevindingen + onzekerheid
Ruwe externe URL’s ophalen
Market & Sentiment Analyst (LLM)
Nieuws, sentiment, regime-features
Sentimentoordeel + bronkwaliteit + hype/misleiding-vlaggen
Tools gebruiken in dezelfde context als vijandige tekst
Risk Red-Team (LLM)
Hypothese + bewijs
Tegenargumenten, tegenstrijdigheden
Een veto van de Risk Engine opheffen
Evaluator/Skeptic (LLM + code)
Backtests, ledger
Overfitting-/lookahead-/overlevingsbias-rapport, post-mortems
Resultaten aanpassen
Data Gateway & Store (code)
Externe bronnen
Genormaliseerde data
Agents sleutels geven
Feature & Signal Service (code)
Store
Indicatoren, regelsignalen
Netwerkverkeer
Risk Engine (code)
Hypothese, marktstaat
Goedkeuren/afwijzen + redenen
Door LLM overruled worden
Paper Engine + Backtester + Reporter (code)
Goedgekeurde orders
Virtuele fills, ledger, metrics
Echte accounts aanraken
10.5 Programmeertalen en frameworks
Python 3.12 (Freqtrade vereist ≥ 3.11 [O]; TradingAgents gebruikt een recentere versie in zijn voorbeeld, dus controleer compatibiliteit vóór het vastzetten) · pandas of Polars, PyArrow, DuckDB · Pydantic v2 (typed agent-uitvoer) · httpx + tenacity (calls/retries) · FastAPI (interne read-API) · Streamlit (dashboard) · pytest + hypothesis (property tests) · ruff + mypy · lockfile (uv of pip-tools) · Docker Desktop/WSL2 · Ollama · LangGraph · pandas-ta of TA-Lib [E] · structlog voor JSON-logs.
10.6 Aanbevolen AI-modellen
• Lokaal (routinewerk): een 8B-model in Q4 (bijvoorbeeld de Qwen3-8B-klasse, ± 5 GB) via Ollama voor classificatie, extractie en samenvatten [D]. Context 4k–8k.
• Cloud (beredeneren): een sterk model voor Orchestrator en Evaluator, met strikt dagbudget; controleer actuele tarieven bij aankoop. Ik ben zelf een Claude-model; weeg dit advies dus kritisch en benchmark gerust met andere aanbieders op je eigen golden set.
• Routering: goedkoop/lokaal voor volume, duur alleen voor beslissende stappen; lage temperatuur, gestructureerde uitvoer, caching, vaste prompt-versies.
• Kwaliteitsmeting: golden set met bekende antwoorden uit je eigen DB; meet hallucinatiegraad en kosten per cyclus. Behandel modelkennis van historische periodes als besmet.
10.7 Benodigde hardware
Je laptop volstaat voor fase 0–5. Controleer RAM (≥ 16 GB aanbevolen [E]) en vrije SSD-ruimte (≥ 200 GB voor Parquet-data [E]) en maak back-ups naar een extern station. Voor 24/7 forward-papertrading: VPS met 2 vCPU/4 GB RAM (Freqtrade adviseert minimaal 2 GB/2 vCPU [O]). Geen GPU-cloud nodig.
10.8 Dashboardstructuur (read-only)
Overzicht · Datagezondheid (versheid, gaten, fouten per bron) · Hypotheses & beslissingen (met bewijslinks) · Paperportfolio per strategie en baseline · Backtestlab · Risico & veto-log · Kosten & budgetten (tokens, credits) · Agentkwaliteit (golden set, hallucinaties, injectietests) · Systeemstatus/kill switch (alleen weergave; de schakelaar zit buiten het dashboard).
10.9 Databasearchitectuur
Principe: bi-temporeel: elke rij heeft event_time en ingested_at, zodat een backtest alleen kent wat toen bekend was (point-in-time).
Tabel/groep
Kernvelden
raw_payloads
bron, endpoint, fetched_at, hash, pad (onveranderlijk)
ohlcv
asset, venue, interval, ts_open, o/h/l/c/v, bron, ingested_at, kwaliteitsvlag
dex_trades
chain, pool, token, ts, kant, prijs, hoeveelheid, tx, bron
tokens
chain, mint (identiteit = chain + mint, nooit ticker), symbool, creatie, creator, status, graduatietijd
token_safety_snapshots
bron, ts, vlaggen (json), score
onchain_signals
bron, ts, entiteit, metriek, waarde, creditkosten
sentiment
ts, bron, asset, score, tekst-hash, bronbetrouwbaarheid
hypotheses
id, ts, asset, these, bewijs-ID’s, model, promptversie, status
risk_decisions
hypothese-id, regels, oordeel, redenen
paper_orders / paper_fills / paper_positions / ledger_entries
dubbele boekhouding, idempotente order-ID’s
backtest_runs
code-hash, data_snapshot_id, parameters, metrics, aantal geteste varianten
agent_runs
rol, model, prompt-hash, tokens in/uit, kosten, latency, uitkomst
data_snapshots, config_versions, audit_log
versies en append-only auditspoor
10.10 Gegevensverwerking
Fetch → valideren (schema, bereik, monotone tijd, gaten) → normaliseren (UTC, decimalen, symbool-mapping via contractadres) → dedupliceren → opslaan → features → snapshot. Kruiscontrole van majors tussen Binance en CoinGecko binnen een tolerantie. Voor memecoins: koppel bonding-curve-adres aan het PumpSwap-pool-adres na graduatie, bewaar dode tokens en markeer onbeschikbare uitgangen. Wees alert op labels: wallet-labels zoals ‘Smart Money’ worden vaak achteraf toegekend; een label van vandaag op een trade van vorig jaar is vooruitkijkbias [E]. Bewaar labels met hun opvraagdatum.
10.11 Papertradingengine
• Virtuele portefeuille per strategie, plus baseline-schaduwportefeuilles.
• Fills: nooit op dezelfde candle als het signaal; eerst op de volgende open (of volgende blok bij DEX). Parameters voor fee, slippage, vertraging (blokken/seconden) en faalkans.
• Pump.fun-kosten: lees de officiële feepagina en leg protocol-, creator- en platformfee vast als configuratie [O]; de bonding-curveformules haal je uit de programmadocumentatie/IDL en test je tegen echte on-chain trades [E].
• Positielimieten: maximum als percentage van pool-liquiditeit; maximum blootstelling; maximum verlies per dag/per strategie (dan stopt de strategie).
• Ledger: dubbele boekhouding, append-only, idempotente orders, reconciliatietest.
• Klok: gesimuleerd in backtests, UTC-wandklok in forward-modus.
10.12 Backtestingomgeving
1.  Data-snapshot vastleggen vóór elke run (ID in het resultaat).
2.  Splits: training → validatie → testset die pas na bevriezing van de strategie wordt geopend.
3.  Walk-forward; alle geteste varianten tellen en worden gerapporteerd.
4.  Kosten- en slippagegevoeligheid (× 2) en regime-uitsplitsing (stijgend/dalend/zijwaarts).
5.  Freqtrade lookahead-analysis en recursive-analysis op elke strategie [O]; extra eigen ‘toekomst-weggooien’-test voor niet-Freqtrade-code.
6.  Benchmarks: buy-and-hold, eenvoudige trendregel, willekeurige instap met dezelfde kosten.
7.  Minimale steekproef: onder 100 trades is de conclusie ‘onbeslist’.
8.  Memecoins: inclusief dode tokens, mislukte uitgangen en liquiditeitsverlies.
9.  LLM-agents: replay alleen met point-in-time data; het hoofdbewijs is de forward-test.
10.13 Logging en monitoring
Gestructureerde JSON-logs met correlatie-ID per cyclus; volledig agentspoor (prompt-hash, tool-calls, uitvoer); metriek: datavolheid, API-fouten, credits/tokens, cyclusduur, veto-percentage, hallucinatietreffers; meldingen via een privékanaal; scrubber zodat sleutels nooit in logs komen; dagelijks rapport; bewaartermijn vastgelegd.
10.14 Foutafhandeling
Retry met exponentiële backoff en jitter bij 429/5xx; circuit breaker en fallback-bron per provider; stale of onzeker → geen signaal (veilig standaardgedrag); idempotente jobs; checkpoint/hervatten (LangGraph ondersteunt dit [O repo]); ongeldige LLM-uitvoer → één herstelpoging, daarna verwerpen; budget op → terugval op deterministische baseline; engine herstelt na crash uit de ledger; schema-drift gedetecteerd door contracttests (let op: Nansen heeft in 2026 een product stopgezet).
10.15 Beveiliging
Zie 6.2: zones, geen sleutels/signeercode, allowlist, kill switch, budgetgovernor, geheimenscan, versies vastzetten, geen installers uit zoekresultaten.
10.16 Teststrategie
• Unit: fee-/slippagewiskunde, ledger-invariant (som blijft nul).
• Property-based: duizenden willekeurige ordervolgordes.
• Contract: opgenomen API-fixtures + wekelijkse live smoke-test.
• Datakwaliteit: gaten, duplicaten, tijdzones, tolerantie tussen bronnen.
• Lookahead: uitkomst blijft identiek als toekomstige data wordt verwijderd.
• Agent-evals: golden set (50–100 vragen); verifiërende code controleert getallen; injectietests met kwaadaardige tokennamen en tweets.
• Chaos: bron uitschakelen, vertraagde data, 429-stormen.
• Beveiliging: geen signeerbibliotheek in de lockfile, geheimenscan, egress-allowlist.
• Regressie: bevroren ‘golden’ backtestresultaten.
10.17 Ontwikkelingsfasen met acceptatiecriteria
Doorlooptijden zijn schattingen bij deeltijds werk [E]. Drempels zijn voorstellen: leg ze vast vóór je de resultaten ziet.
Fase
Inhoud
Acceptatiecriteria
0. Fundament (≈ 1 wk)
Repo, lockfile, container, secrets-beleid, CI, kill-switch-skelet, beslissingslogsjabloon
Geheimenscan schoon; CI faalt aantoonbaar zodra een signeerbibliotheek wordt toegevoegd; container bereikt alleen allowlist-hosts; geen wallet-software geïnstalleerd; datalicenties genoteerd
1. Data majors (≈ 1–2 wk)
Binance bulk + CoinGecko, Parquet, kwaliteitschecks
BTC/ETH/SOL/DOGE 1u- en 1d-data tot gisteren; gatenpercentage gedocumenteerd (< 0,1% of verklaard); bronverschil binnen afgesproken tolerantie; alles UTC; herbouw uit raw reproduceert dezelfde data-snapshot
2. Backtester & baselines (≈ 2 wk)
Freqtrade + tweede engine als kruiscontrole, kostenmodel, baselines
Beide engines geven vergelijkbare uitkomst voor dezelfde regel (zelfde trades, afwijking in rendement binnen vooraf bepaalde tolerantie); lookahead-analysis geslaagd; rapporten tonen kosten, benchmarks en aantal geteste varianten
3. Paper + Risk Engine (≈ 2 wk)
Deterministische engine, ledger, veto-regels
Ledger-invariant houdt stand in property-tests; backtest-replay door de engine reproduceert de backtest-PnL binnen tolerantie; elke risicoregel heeft een test; crash-herstel getest; geen netwerk behalve prijsfeed
4. Agents v1 (≈ 3 wk)
Orchestrator + één analist, gestructureerde uitvoer, budgetten
Doel: ≥ 95% van numerieke beweringen verifieerbaar in de golden set; 0 tool-calls buiten allowlist in 1.000 runs incl. injectietests; geldige JSON ≥ 99% na één herstelpoging; kosten per cyclus binnen budget; ablatierapport tegen de baseline
5. Dashboard & monitoring (≈ 1–2 wk)
Read-only dashboard, alerts, dagrapport
Geen schrijfendpoints (aangetoond); chaos-test activeert de versheidsalert binnen de afgesproken tijd; kostenpaneel wijkt < 5% af van facturen/dashboards van aanbieders
6. Memecoin-onderzoek, shadow mode (≈ 3–4 wk)
GeckoTerminal/DexScreener live, veiligheidsfilters, simulator met bonding-curve-impact
Dataset bevat dode/mislukte tokens en rapporteert hun aandeel; tokens op (chain, mint); simulator reproduceert prijspaden van ≥ 5 voorbeeldtokens binnen afgesproken tolerantie; veiligheidsfilter weert een vooraf samengestelde set bekende rug-voorbeelden; er is technisch geen weg naar echte orders
7. Forward papertrading + beslispoort (≥ 8–12 wk)
Strategieën bevroren (hash), live paper naast baselines, wekelijkse review
≥ 100 simulaties of expliciet ‘onbeslist’; nettoresultaat t.o.v. baselines met onzekerheidsmarge; drawdown binnen vooraf gekozen limiet; ablatie toont meerwaarde per agent; verschil backtest vs forward verklaard; geen openstaande incidenten. Uitkomsten: stoppen, bijsturen of uitbreiden. Geen overgang naar echt geld in dit plan.
8. Verrijking (optioneel)
Nansen/Dune alleen als een vooraf geformuleerde hypothese het eist
Vooraf budget en hypothese; meetbare verbetering t.o.v. de gratis bronnen; creditkosten gelogd
10.18 Verwachte kosten
Fase 0–5: $0 (configuratie 1), plus een eventueel LLM-budget. Fase 6–7: ± $40–90/maand (configuratie 2). Configuratie 3 (± $800–1.000) wordt niet aanbevolen.
10.19 Technische beperkingen
• Geen officiële TradingView-data-API en geen officiële Pump.fun-data-API.
• Rate limits (GeckoTerminal 30/min) en creditmodellen beperken de doorloopsnelheid.
• Dune is zonder betaald plan of trial niet programmeerbaar.
• 8 GB VRAM beperkt lokale modellen tot ≈ 8B (Q4) met korte context.
• LLM-uitvoer is niet-deterministisch: herhaalbaarheid vraagt vaste prompts, lage temperatuur en opgeslagen uitvoer.
• MEV/sandwich-effecten en bots bij lanceringen zijn slechts bij benadering te simuleren.
• Labels en ‘smart money’-lijsten kunnen vooruitkijkbias bevatten.
11. Wat bestaat echt, wat moet gebouwd worden, wat is niet aan te raden
Bestaat (verifieerbaar)
Moet je zelf bouwen
Niet haalbaar of niet aan te raden
Nansen REST + MCP + CLI [O] · Dune REST + MCP + CLI [O] · CoinStats REST + MCP [O] · Binance bulkdata [D] · GeckoTerminal-API [O] · Freqtrade (dry-run, lookahead-analysis) [O] · TradingAgents als referentie [D/O] · RugCheck- en GoPlus-API [D/O] · TradingView-webhookalerts (betaald) [D]
Data Gateway · Parquet-store · Feature & Signal Service · Paper Engine + ledger · Risk Engine · memecoin-simulator · Evaluator · dashboard · golden-set-evals
Data uit TradingView halen via een API (bestaat niet) · TradingView-papertrading automatiseren · Pump.fun scrapen of botten zonder uitdrukkelijke toestemming · een LLM-backtest op oude perioden als bewijs gebruiken · winstgaranties · een nauwkeurige MEV-reconstructie
12. Beslissingen die ik van jou nodig heb
1.  Akkoord om met configuratie 1 (gratis) te starten en pas in fase 6 naar configuratie 2 te kijken?
2.  Majors eerst (aanbevolen) of memecoins meteen? Ik adviseer majors, omdat de data schoon is en overlevingsbias daar een kleiner probleem is.
3.  Mag een cloud-LLM worden gebruikt (marktdata en hypotheses verlaten dan je machine), of werk je strikt lokaal?
4.  Wat zijn je RAM en vrije SSD-ruimte? Dat bepaalt of fase 0–5 volledig lokaal kan.
Controleer zelf vóór het aanmaken van een account de actuele voorwaarden, leeftijdseisen (Pump.fun: 18+) en beschikbaarheid in België; ik heb dat niet voor jou getest. Dit document is onderzoek en geen financieel of fiscaal advies.