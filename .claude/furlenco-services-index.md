# Furlenco Services Index
> GitHub org: **Kieraya** — Last updated: 2026-06-29 (auto-refreshed daily)
> Total repos: **345** in Kieraya org · **11** personal (shyamu-furlenco)

---

## Core Backend (Java)

| Repo | Description | Language | Default Branch |
|------|-------------|----------|----------------|
| [sms](https://github.com/Kieraya/sms) | Subscription Management System (SMS) | Java | main |
| [furbooks](https://github.com/Kieraya/furbooks) | Double Entry Bookkeeping for HoK's customers | Java | main |
| [garuda](https://github.com/Kieraya/garuda) | Internal logistics system (Transporter replacement) | Java | staging |
| [wms-core](https://github.com/Kieraya/wms-core) | Internal WMS | Java | production |
| [wmsl](https://github.com/Kieraya/wmsl) | WMS Layer — abstraction for underlying WMS implementations | Java | production |
| [lms](https://github.com/Kieraya/lms) | LMS — carrier-agnostic logistics management system | Java | production |
| [bifrost](https://github.com/Kieraya/bifrost) | Bridge between the storefront and the fulfillment services | Java | release/production |
| [palantir](https://github.com/Kieraya/palantir) | Platform services logic computation | Java | main |
| [portkey](https://github.com/Kieraya/portkey) | API gateway for external vendor services | Java | main |
| [refunds](https://github.com/Kieraya/refunds) | Refund Service for HoK | Java | production |
| [delphi](https://github.com/Kieraya/delphi) | Risk engine for HoK | Java | production |
| [gringotts-evolved](https://github.com/Kieraya/gringotts-evolved) | Evolved version of gringotts | JavaScript | release/production |
| [muneem](https://github.com/Kieraya/muneem) | Accounting, Billing, and Invoicing of Monthly Rentals | Java | master |

---

## Go Services

| Repo | Description | Language | Default Branch |
|------|-------------|----------|----------------|
| [mozart](https://github.com/Kieraya/mozart) | Checkout orchestrator for Furlenco 2.0 | Go | release/production |
| [cart](https://github.com/Kieraya/cart) | Cart service | Go | release/production |
| [accio](https://github.com/Kieraya/accio) | Aggregator between dependent microservices (plutus, godfather, serviceability, availability) | Go | release/production |
| [ollivanders](https://github.com/Kieraya/ollivanders) | | Go | release/production |
| [ciago](https://github.com/Kieraya/ciago) | | Go | release/production |
| [legos](https://github.com/Kieraya/legos) | Layout Service powering all platforms | Go | release/production |
| [segmentation](https://github.com/Kieraya/segmentation) | API for uploading CSV files with segments mapped to users | Go | release/production |
| [go-plutus](https://github.com/Kieraya/go-plutus) | | PLpgSQL | release/production |

---

## Frontend & BFF

| Repo | Description | Language | Default Branch |
|------|-------------|----------|----------------|
| [janus](https://github.com/Kieraya/janus) | Mono Repo Desktop + Mweb | TypeScript | release/production |
| [sentinel](https://github.com/Kieraya/sentinel) | BFF for core service | TypeScript | main |
| [panem](https://github.com/Kieraya/panem) | Customer Service | JavaScript | release/production |
| [gandalf](https://github.com/Kieraya/gandalf) | Admin Module / CMS System | JavaScript | release/production |
| [core-ui](https://github.com/Kieraya/core-ui) | | TypeScript | main |
| [orbit](https://github.com/Kieraya/orbit) | CLM's resurrection | TypeScript | main |

---

## Mobile

| Repo | Description | Language | Default Branch |
|------|-------------|----------|----------------|
| [agora](https://github.com/Kieraya/agora) | Android client for Furlenco | Kotlin | master |
| [Gotham](https://github.com/Kieraya/Gotham) | iOS 2.0 CodeBase | Swift | develop |

---

## Communications & Notifications

| Repo | Description | Language | Default Branch |
|------|-------------|----------|----------------|
| [flash](https://github.com/Kieraya/flash) | Total end to end communication channel | Ruby | master |

---

## Internal Tools & AI

| Repo | Description | Language | Default Branch |
|------|-------------|----------|----------------|
| [accountant](https://github.com/Kieraya/accountant) | Furlenco's agentic AI system for Furbooks invoice-cycle reconciliation | Python | main |
| [ai-skills](https://github.com/Kieraya/ai-skills) | Common repository of all AI skills being used in Furlenco | Python | main |
| [natarajs-tech-specs](https://github.com/Kieraya/natarajs-tech-specs) | | Mermaid | main |
| [evolve-chakra](https://github.com/Kieraya/evolve-chakra) | Appsmith app for Chakra | JavaScript | master |
| [evolve-clm](https://github.com/Kieraya/evolve-clm) | CLM Appsmith Project | JavaScript | master |
| [furlenco-app-config-master](https://github.com/Kieraya/furlenco-app-config-master) | Helm project app_config.json and config.json for all services | — | main |
| [godX](https://github.com/Kieraya/godX) | Offer engine (Java Godfather revamp) | Java | release/production |

---

## Legacy / Deprecated

| Repo | Description | Language | Default Branch |
|------|-------------|----------|----------------|
| [pandora](https://github.com/Kieraya/pandora) | Subscriptions and Orders Management for Furlenco Unlmtd | Ruby | master |
| [CIA](https://github.com/Kieraya/CIA) | | JavaScript | release/production |
| [cia-evolve](https://github.com/Kieraya/cia-evolve) | | JavaScript | release/production |
| [lenco-sales](https://github.com/Kieraya/lenco-sales) | Portal for Customer Management | JavaScript | master |
| [gatekeeper](https://github.com/Kieraya/gatekeeper) | Authentication and Authorization for Admin Users | Ruby | master |
| [lenco-unlimited](https://github.com/Kieraya/lenco-unlimited) | | TypeScript | release/production |
| [shutter](https://github.com/Kieraya/shutter) | The frontend of the warehouse | JavaScript | master |
| [logging-service](https://github.com/Kieraya/logging-service) | Logs necessary user events | Java | master |
| [unlmtd-desktop](https://github.com/Kieraya/unlmtd-desktop) | | TypeScript | release/production |
| [drot-plutus](https://github.com/Kieraya/drot-plutus) | Dashboard for plutus | TypeScript | release/production |
| [mossad](https://github.com/Kieraya/mossad) | | JavaScript | release/production |
| [test-scan-vulnerabilities](https://github.com/Kieraya/test-scan-vulnerabilities) | | TypeScript | staging |

---

## Key Integration Map

| From | To | Protocol | Notes |
|------|----|----------|-------|
| SMS (sms) | Furbooks (furbooks) | Kafka | Async; Furbooks lags SMS by hours |
| SMS (sms) | LMS (lms) | Internal REST | Logistics dispatch |
| SMS (sms) | Garuda (garuda) | Internal REST | Internal logistics |
| SMS (sms) | WMS Core (wms-core) | Internal REST | Warehouse ops |
| Mozart | Cart, Accio, Serviceability | REST | Checkout orchestration |
| Accio | Plutus, Godfather, Serviceability, Availability | REST | Search & filter aggregation |
| Gandalf / Panem | SMS, Furbooks | REST | Admin / Customer service |
| Bifrost | SMS, WMS Layer (wmsl) | Internal | Storefront ↔ fulfillment bridge |
| Palantir | Multiple platform services | Internal | Cross-service logic computation |
| Portkey | External vendor APIs | REST | Payment & vendor gateway |
| Delphi | Fortknox, SMS | Internal | Risk decisions |
| Flash | All services | Event-driven | Notifications & communications |

---

## User Personal Repos (shyamu-furlenco)

| Repo | Description | Language | Default Branch |
|------|-------------|----------|----------------|
| [codes](https://github.com/shyamu-furlenco/codes) | This mono-repo (analytics, data tooling, backend service exploration) | JavaScript | main |
| [Data-Repo](https://github.com/shyamu-furlenco/Data-Repo) | | — | main |
| [Databricks](https://github.com/shyamu-furlenco/Databricks) | | PLpgSQL | main |
| [Databricks_Workspace](https://github.com/shyamu-furlenco/Databricks_Workspace) | | Jupyter Notebook | main |
| [databricks_mcp](https://github.com/shyamu-furlenco/databricks_mcp) | Databricks MCP configuration | Python | main |
| [databricks_mcp_claude_desktop](https://github.com/shyamu-furlenco/databricks_mcp_claude_desktop) | Databricks MCP for claude desktop configuration | Python | main |
| [furbooks-automation](https://github.com/shyamu-furlenco/furbooks-automation) | | Python | main |
| [furlenco-teams](https://github.com/shyamu-furlenco/furlenco-teams) | Queries, notebooks, jobs related to all teams in Furlenco | Jupyter Notebook | main |
| [metabase-queries](https://github.com/shyamu-furlenco/metabase-queries) | | PLpgSQL | main |
| [p360_codes](https://github.com/shyamu-furlenco/p360_codes) | | PLpgSQL | main |
| [sms_bridge](https://github.com/shyamu-furlenco/sms_bridge) | | Python | main |

---

## Uncategorized (300 repos)

All remaining Kieraya repos not yet assigned to a named category above.

| Repo | Description | Language | Default Branch |
|------|-------------|----------|----------------|
| [.github](https://github.com/Kieraya/.github) | Central org repo | — | main |
| [AK-47](https://github.com/Kieraya/AK-47) | | TypeScript | master |
| [AWS-Forecast](https://github.com/Kieraya/AWS-Forecast) | | — | master |
| [AgX](https://github.com/Kieraya/AgX) | Customer Retention Platform of Furlenco | TypeScript | release/production |
| [Alfred-API-Automated](https://github.com/Kieraya/Alfred-API-Automated) | | — | master |
| [Android-APKs-Someone-PleaseDelete-vishnu](https://github.com/Kieraya/Android-APKs-Someone-PleaseDelete-vishnu) | | — | main |
| [Android_Automation_Script](https://github.com/Kieraya/Android_Automation_Script) | Android Cart and Subscription script | HTML | master |
| [AppBotic](https://github.com/Kieraya/AppBotic) | | Java | feature/base-repo |
| [Appium](https://github.com/Kieraya/Appium) | | — | master |
| [Asgard](https://github.com/Kieraya/Asgard) | Warehouse App Repository | Kotlin | master |
| [AssessmentMobile](https://github.com/Kieraya/AssessmentMobile) | QA mobile testing framework for iOS and Android | Java | master |
| [Batcave](https://github.com/Kieraya/Batcave) | Android Repo | Java | master |
| [Bifrost-RN](https://github.com/Kieraya/Bifrost-RN) | Common React Native repo for Android and iOS | JavaScript | master |
| [CaveMan](https://github.com/Kieraya/CaveMan) | | Java | master |
| [Cloudflare-Worker-Recipies](https://github.com/Kieraya/Cloudflare-Worker-Recipies) | | JavaScript | master |
| [Fl-schema-checker](https://github.com/Kieraya/Fl-schema-checker) | | — | main |
| [Furlenco-VPN](https://github.com/Kieraya/Furlenco-VPN) | Ansible provisioning script to add/remove users & SSH keys | — | master |
| [Furryhire](https://github.com/Kieraya/Furryhire) | Recruitment made easy for people who are lazy | Ruby | master |
| [Garage](https://github.com/Kieraya/Garage) | Consumer app: iOS | Swift | master |
| [Godfather](https://github.com/Kieraya/Godfather) | I'm gonna make him an offer he can't refuse. | Go | release/production |
| [HaptikSwiftImplemetation](https://github.com/Kieraya/HaptikSwiftImplemetation) | | Swift | master |
| [Mandalore](https://github.com/Kieraya/Mandalore) | | TypeScript | master |
| [Mobile-Automation](https://github.com/Kieraya/Mobile-Automation) | Android Test Scripts | — | master |
| [Mogambo](https://github.com/Kieraya/Mogambo) | Test cases for Android app | Java | master |
| [PaymentSDK](https://github.com/Kieraya/PaymentSDK) | | Objective-C | main |
| [Performance-Test](https://github.com/Kieraya/Performance-Test) | Performance related test cases | Java | main |
| [Sms-fortknox-events](https://github.com/Kieraya/Sms-fortknox-events) | | — | main |
| [Test-iOS](https://github.com/Kieraya/Test-iOS) | | — | master |
| [WebAutomation](https://github.com/Kieraya/WebAutomation) | | Java | master |
| [WebMaster](https://github.com/Kieraya/WebMaster) | | Java | master |
| [ace](https://github.com/Kieraya/ace) | React Mobile Web | TypeScript | master |
| [adarsh-project](https://github.com/Kieraya/adarsh-project) | A model project to clone from for new Go services | Go | main |
| [airflow-scheduler](https://github.com/Kieraya/airflow-scheduler) | | Python | main |
| [alfred](https://github.com/Kieraya/alfred) | Your Own Private Order Management Butler | Ruby | master |
| [alfred-automated-jobs](https://github.com/Kieraya/alfred-automated-jobs) | | — | master |
| [analytics-dashboard-ui](https://github.com/Kieraya/analytics-dashboard-ui) | | HTML | master |
| [angular-payments](https://github.com/Kieraya/angular-payments) | AngularJS directives for formatting, validating payments | HTML | master |
| [apollo](https://github.com/Kieraya/apollo) | Media management service for video uploads and processing | Go | release/production |
| [appsmith-ibrahim](https://github.com/Kieraya/appsmith-ibrahim) | | — | main |
| [appsmith-poc](https://github.com/Kieraya/appsmith-poc) | Code for Appsmith POC | — | main |
| [ath-health-reports](https://github.com/Kieraya/ath-health-reports) | ATH Health Reports | HTML | main |
| [athena](https://github.com/Kieraya/athena) | | JavaScript | master |
| [atlas](https://github.com/Kieraya/atlas) | Lead Management, done right! | Ruby | master |
| [atom](https://github.com/Kieraya/atom) | | — | main |
| [aurora](https://github.com/Kieraya/aurora) | Self serve dashboard backend | — | release/production |
| [availability-go](https://github.com/Kieraya/availability-go) | API client for availability services | Go | main |
| [awsforecast](https://github.com/Kieraya/awsforecast) | | Jupyter Notebook | master |
| [axl](https://github.com/Kieraya/axl) | | — | release/production |
| [azkaban](https://github.com/Kieraya/azkaban) | Last Mile 2.0 Android Application | Kotlin | master |
| [b2b-landing](https://github.com/Kieraya/b2b-landing) | | Astro | main |
| [beorn](https://github.com/Kieraya/beorn) | Desktop UI serving app | JavaScript | release/production |
| [billing-cycle](https://github.com/Kieraya/billing-cycle) | | Kotlin | main |
| [blackbox](https://github.com/Kieraya/blackbox) | Repository for time series forecasting | HTML | master |
| [blackbox1.1](https://github.com/Kieraya/blackbox1.1) | | — | master |
| [blackbox2](https://github.com/Kieraya/blackbox2) | | — | master |
| [bob](https://github.com/Kieraya/bob) | | JavaScript | main |
| [brimstone](https://github.com/Kieraya/brimstone) | A wrapper for native Go HTTP client | Go | main |
| [bringer](https://github.com/Kieraya/bringer) | | Go | main |
| [bumblebee](https://github.com/Kieraya/bumblebee) | Upgraded Mobile Web App Repo | TypeScript | release/production |
| [caffeine](https://github.com/Kieraya/caffeine) | Catalogue Service | Ruby | master |
| [caravel](https://github.com/Kieraya/caravel) | Data exploration platform (visual, intuitive, interactive) | Python | master |
| [cart-go](https://github.com/Kieraya/cart-go) | Golang API client for Cart Service | Go | main |
| [chameleon](https://github.com/Kieraya/chameleon) | AB Testing | Ruby | master |
| [charts](https://github.com/Kieraya/charts) | Helm charts | Mustache | master |
| [chewie](https://github.com/Kieraya/chewie) | Loyalty Service | TypeScript | release/production |
| [chimera](https://github.com/Kieraya/chimera) | Prava's monolith ecommerce solution | TypeScript | release/production |
| [cia-unlmtd](https://github.com/Kieraya/cia-unlmtd) | Support for UNLMTD 1.0 | JavaScript | release/production |
| [clm](https://github.com/Kieraya/clm) | CLM v2 | JavaScript | master |
| [codeowner-test](https://github.com/Kieraya/codeowner-test) | Testing file locking | — | main |
| [collector](https://github.com/Kieraya/collector) | Collector-in-Chief at Furlenco | Java | master |
| [concierge](https://github.com/Kieraya/concierge) | | — | main |
| [config-master](https://github.com/Kieraya/config-master) | | Go | main |
| [consumer-api-auto](https://github.com/Kieraya/consumer-api-auto) | | HTML | main |
| [consumer-auto-api](https://github.com/Kieraya/consumer-auto-api) | | HTML | main |
| [consumer-ui-auto](https://github.com/Kieraya/consumer-ui-auto) | | Java | main |
| [contract_checker](https://github.com/Kieraya/contract_checker) | | Ruby | master |
| [cookbook](https://github.com/Kieraya/cookbook) | | JavaScript | master |
| [couponstudio](https://github.com/Kieraya/couponstudio) | Coupon Studio — GodX self-serve coupon creation | TypeScript | main |
| [core_models](https://github.com/Kieraya/core_models) | Furlenco core models | Ruby | master |
| [cronjob-manager](https://github.com/Kieraya/cronjob-manager) | | — | main |
| [dashboard](https://github.com/Kieraya/dashboard) | | — | master |
| [data-platform](https://github.com/Kieraya/data-platform) | | — | staging |
| [delphi-fortknox-script](https://github.com/Kieraya/delphi-fortknox-script) | | Python | main |
| [destiny](https://github.com/Kieraya/destiny) | | — | release/production |
| [docker-web](https://github.com/Kieraya/docker-web) | Run web stack on docker for dev purposes | — | master |
| [drot](https://github.com/Kieraya/drot) | | Dockerfile | release/staging |
| [drot-aurora](https://github.com/Kieraya/drot-aurora) | Frontend of the Aurora (self serve dashboard) | CSS | release/production |
| [dukaan](https://github.com/Kieraya/dukaan) | Furlenco Offline Store | TypeScript | release/production |
| [efk-k8s-cluster](https://github.com/Kieraya/efk-k8s-cluster) | EFK (Elasticsearch-Fluentd-Kibana) cluster on Kubernetes | Shell | master |
| [emails-receiver](https://github.com/Kieraya/emails-receiver) | Receive emails and process them | Ruby | master |
| [enlil](https://github.com/Kieraya/enlil) | Frontend client for Rubeus auth gateway | TypeScript | main |
| [esl](https://github.com/Kieraya/esl) | External Storefront Layer | Java | main |
| [evolve-clm-poc](https://github.com/Kieraya/evolve-clm-poc) | Appsmith CLM POC | — | master |
| [evolve-clm-super-admin](https://github.com/Kieraya/evolve-clm-super-admin) | | — | main |
| [evolve-shutters](https://github.com/Kieraya/evolve-shutters) | | JavaScript | staging |
| [evolve-shutters-v2](https://github.com/Kieraya/evolve-shutters-v2) | | JavaScript | staging |
| [exotel](https://github.com/Kieraya/exotel) | Ruby wrapper for the Exotel API | Ruby | master |
| [exotel-customer-consent](https://github.com/Kieraya/exotel-customer-consent) | | JavaScript | main |
| [fbchatbot](https://github.com/Kieraya/fbchatbot) | Chatbot for Facebook Messenger | JavaScript | master |
| [ffe-api-auto](https://github.com/Kieraya/ffe-api-auto) | | Java | main |
| [fl-firezonevpn](https://github.com/Kieraya/fl-firezonevpn) | | — | main |
| [fortknox](https://github.com/Kieraya/fortknox) | Billing and Invoicing Service for HoK | Java | staging |
| [fortknox-prototype](https://github.com/Kieraya/fortknox-prototype) | Prototyping project for Fortknox accounting patterns | Java | master |
| [fortknox-scheduler](https://github.com/Kieraya/fortknox-scheduler) | Fortknox scheduler | HTML | staging |
| [fulfilment-engine](https://github.com/Kieraya/fulfilment-engine) | Fulfilment Engine | Java | main |
| [fulfilmentengine-test-automation](https://github.com/Kieraya/fulfilmentengine-test-automation) | | Java | main |
| [furbooks-cycle-analyzer](https://github.com/Kieraya/furbooks-cycle-analyzer) | Daily missing Furbooks invoice cycle analysis with Slack reporting | Python | main |
| [furgo-network-broker](https://github.com/Kieraya/furgo-network-broker) | | Go | main |
| [furlen](https://github.com/Kieraya/furlen) | URL Shortening Service | Ruby | master |
| [furlen-serverless](https://github.com/Kieraya/furlen-serverless) | | JavaScript | master |
| [furlenco-ingress](https://github.com/Kieraya/furlenco-ingress) | | — | master |
| [furlenco-infra](https://github.com/Kieraya/furlenco-infra) | Furlenco infrastructure as code | — | main |
| [furlenco-infra-utils](https://github.com/Kieraya/furlenco-infra-utils) | | Shell | main |
| [furlenco-k8s](https://github.com/Kieraya/furlenco-k8s) | | — | main |
| [furlenco-secret-santa](https://github.com/Kieraya/furlenco-secret-santa) | A web app to play secret santa among furlencans | Vue | master |
| [furlenco-temporal](https://github.com/Kieraya/furlenco-temporal) | | Shell | main |
| [furlenco_in](https://github.com/Kieraya/furlenco_in) | Used for 2FA Cloudflare check | JavaScript | master |
| [furlencode](https://github.com/Kieraya/furlencode) | Annual Furlenco Hackathon | JavaScript | master |
| [furlencotestbot](https://github.com/Kieraya/furlencotestbot) | A chatbot server engine | JavaScript | master |
| [furln](https://github.com/Kieraya/furln) | New URL shortener service | JavaScript | main |
| [fursql](https://github.com/Kieraya/fursql) | Lambda Function for READ-ONLY SQL queries on RDS | Python | main |
| [ganaka](https://github.com/Kieraya/ganaka) | HR Requirement Calculator for Product & Tech | Java | staging |
| [gandalf-evolve](https://github.com/Kieraya/gandalf-evolve) | Admin Module / CMS System (evolved) | — | release/production |
| [gatekeeper-go](https://github.com/Kieraya/gatekeeper-go) | | Go | main |
| [gatekeeper-maven](https://github.com/Kieraya/gatekeeper-maven) | Maven repo for Gatekeeper (Spring applications) | Java | master |
| [gatekeeper_gem](https://github.com/Kieraya/gatekeeper_gem) | Rails engine for auth-related caching | Ruby | master |
| [gatling-perf-all](https://github.com/Kieraya/gatling-perf-all) | | Java | main |
| [gatling-scripts](https://github.com/Kieraya/gatling-scripts) | Gatling Scripts Repository | Java | main |
| [git-tag-poc](https://github.com/Kieraya/git-tag-poc) | Git Tagging CI/CD POC | Java | main |
| [go-commons](https://github.com/Kieraya/go-commons) | | — | main |
| [go-utility-suite](https://github.com/Kieraya/go-utility-suite) | | Go | main |
| [goTel](https://github.com/Kieraya/goTel) | Telemetry abstraction for Go services (Datadog / OpenTelemetry) | Go | main |
| [godfather-pocs](https://github.com/Kieraya/godfather-pocs) | POCs related to godfather | Go | master |
| [gpoc](https://github.com/Kieraya/gpoc) | | — | main |
| [grimoire](https://github.com/Kieraya/grimoire) | Just a better HTTP client | Go | main |
| [gringotts](https://github.com/Kieraya/gringotts) | | JavaScript | release/production |
| [gringotts-go](https://github.com/Kieraya/gringotts-go) | API Client for Golang | Go | main |
| [gringotts-nest](https://github.com/Kieraya/gringotts-nest) | Gringotts reborn (NestJS) | TypeScript | release/production |
| [gringotts-pocs](https://github.com/Kieraya/gringotts-pocs) | | JavaScript | — |
| [grogu](https://github.com/Kieraya/grogu) | Furlenco Reborn Mobile Web | TypeScript | release/production |
| [gtm-events](https://github.com/Kieraya/gtm-events) | Library to fire GTM events | TypeScript | release/production |
| [hela](https://github.com/Kieraya/hela) | Ruby On Jets based AB test platform | Ruby | master |
| [hephaestus](https://github.com/Kieraya/hephaestus) | | TypeScript | main |
| [hephaestus-qa](https://github.com/Kieraya/hephaestus-qa) | | Java | master |
| [hok-automation-framework](https://github.com/Kieraya/hok-automation-framework) | | Java | main |
| [hok-temporal](https://github.com/Kieraya/hok-temporal) | Workflow and Scheduling Service for HoK | Java | staging |
| [howler](https://github.com/Kieraya/howler) | Slack bot for Jira estimate reminders | JavaScript | master |
| [httpclient-go](https://github.com/Kieraya/httpclient-go) | Custom HTTP client for Go | — | main |
| [hulk](https://github.com/Kieraya/hulk) | Desktop web UI app | TypeScript | release/production |
| [iOSCertificates](https://github.com/Kieraya/iOSCertificates) | Profile and certificates for CircleCI integration | — | main |
| [infra](https://github.com/Kieraya/infra) | | Shell | main |
| [infra-helm-template](https://github.com/Kieraya/infra-helm-template) | Generic helm template for deployment | — | main |
| [interviews](https://github.com/Kieraya/interviews) | Shared platform for assignment reviews | — | master |
| [jarvis](https://github.com/Kieraya/jarvis) | Data & Analytics companion for Furlenco | JavaScript | master |
| [jayments](https://github.com/Kieraya/jayments) | | JavaScript | master |
| [karma](https://github.com/Kieraya/karma) | | — | main |
| [knowhere](https://github.com/Kieraya/knowhere) | | — | main |
| [kube-prometheus](https://github.com/Kieraya/kube-prometheus) | Use Prometheus to monitor Kubernetes and applications | — | main |
| [kuber](https://github.com/Kieraya/kuber) | Desktop app for cancellation refund updation | TypeScript | master |
| [kubernetes](https://github.com/Kieraya/kubernetes) | Customizations to Kubernetes YAML files | — | master |
| [kyc](https://github.com/Kieraya/kyc) | | TypeScript | — |
| [kyc-email](https://github.com/Kieraya/kyc-email) | | JavaScript | master |
| [kyc-service](https://github.com/Kieraya/kyc-service) | KYC service | Java | master |
| [lampoon-web](https://github.com/Kieraya/lampoon-web) | | HTML | master |
| [lampoon-web-module](https://github.com/Kieraya/lampoon-web-module) | | JavaScript | master |
| [last-mile](https://github.com/Kieraya/last-mile) | | JavaScript | master |
| [last-mile-react-app](https://github.com/Kieraya/last-mile-react-app) | | JavaScript | main |
| [lastmile-droid](https://github.com/Kieraya/lastmile-droid) | Android app for CEMs | Kotlin | master |
| [lego](https://github.com/Kieraya/lego) | Page composition framework for custom consumer facing pages | Ruby | master |
| [lenco-api](https://github.com/Kieraya/lenco-api) | | Ruby | master |
| [lenco-auth](https://github.com/Kieraya/lenco-auth) | Authentication Service | Ruby | master |
| [lenco-blog](https://github.com/Kieraya/lenco-blog) | WordPress blog | PHP | master |
| [lenco-caravel](https://github.com/Kieraya/lenco-caravel) | | Python | master |
| [lenco-jobs](https://github.com/Kieraya/lenco-jobs) | Furlenco Job Portal | Ruby | master |
| [lenco-signature](https://github.com/Kieraya/lenco-signature) | Slack App Helper that generates user's signature | JavaScript | release/production |
| [lenco-unlimited-evolve](https://github.com/Kieraya/lenco-unlimited-evolve) | | TypeScript | release/production |
| [lenco-utility-belt](https://github.com/Kieraya/lenco-utility-belt) | Furlenco's Design System | CSS | master |
| [lenco-web](https://github.com/Kieraya/lenco-web) | Consumer facing pages for Furlenco | CSS | release/production |
| [lma-app-automation](https://github.com/Kieraya/lma-app-automation) | | Java | main |
| [lma-mweb](https://github.com/Kieraya/lma-mweb) | | JavaScript | master |
| [lma-react-native-test](https://github.com/Kieraya/lma-react-native-test) | | TypeScript | master |
| [lms-go](https://github.com/Kieraya/lms-go) | GO API client for LMS services | Go | main |
| [lms-simulator](https://github.com/Kieraya/lms-simulator) | | JavaScript | main |
| [mahi-sql-queries](https://github.com/Kieraya/mahi-sql-queries) | Queries exported from Metabase | PLpgSQL | main |
| [martha](https://github.com/Kieraya/martha) | | Java | master |
| [matrix](https://github.com/Kieraya/matrix) | Data visualisation | JavaScript | master |
| [merch](https://github.com/Kieraya/merch) | Front end for Merchant/Vendor App | JavaScript | master |
| [mercury](https://github.com/Kieraya/mercury) | | TypeScript | main |
| [migration-sms](https://github.com/Kieraya/migration-sms) | | Ruby | main |
| [moengager](https://github.com/Kieraya/moengager) | Notify MoEngage | Ruby | master |
| [monitoring](https://github.com/Kieraya/monitoring) | | Smarty | master |
| [monza-checkout](https://github.com/Kieraya/monza-checkout) | | Go | release/production |
| [muneem-deposits](https://github.com/Kieraya/muneem-deposits) | | Java | master |
| [notes-service](https://github.com/Kieraya/notes-service) | | JavaScript | master |
| [numbers](https://github.com/Kieraya/numbers) | Furlenco Apache Spark Playground | Scala | master |
| [numero](https://github.com/Kieraya/numero) | Numbers UI | JavaScript | master |
| [odin](https://github.com/Kieraya/odin) | | TypeScript | main |
| [onboarding](https://github.com/Kieraya/onboarding) | | JavaScript | master |
| [onboarding-lambda](https://github.com/Kieraya/onboarding-lambda) | Catch discrepancy in Onboarding Process | Java | master |
| [oogway](https://github.com/Kieraya/oogway) | Haproxy Layer for frontend Apps | HTML | release/production |
| [oogway-evolve](https://github.com/Kieraya/oogway-evolve) | Haproxy Layer for frontend Apps (evolved) | HTML | release/production |
| [operations](https://github.com/Kieraya/operations) | | CSS | master |
| [ops](https://github.com/Kieraya/ops) | | Go | master |
| [optimus](https://github.com/Kieraya/optimus) | Furlenco's Desktop App Reborn | TypeScript | release/production |
| [oracle](https://github.com/Kieraya/oracle) | Jira - Slack Integration Service | TypeScript | main |
| [orc](https://github.com/Kieraya/orc) | | Go | release/production |
| [orion](https://github.com/Kieraya/orion) | | — | master |
| [opsworks-cookbooks](https://github.com/Kieraya/opsworks-cookbooks) | Cookbooks for OpsWorks | HTML | release/production |
| [opsworks_custom_env](https://github.com/Kieraya/opsworks_custom_env) | Chef cookbook for OpsWorks custom app config | Ruby | master |
| [oxygen](https://github.com/Kieraya/oxygen) | CMS | JavaScript | master |
| [panem-go](https://github.com/Kieraya/panem-go) | Go client for Panem | Go | main |
| [partner](https://github.com/Kieraya/partner) | Brokers App | Ruby | master |
| [partner-app](https://github.com/Kieraya/partner-app) | | Java | master |
| [payment-health](https://github.com/Kieraya/payment-health) | Repo for all analytics and telemetry regarding our payments' systems health | HTML | funnel-3step |
| [pipes](https://github.com/Kieraya/pipes) | Data pipes | JavaScript | master |
| [plutus](https://github.com/Kieraya/plutus) | | PLpgSQL | release/production |
| [plutus-go](https://github.com/Kieraya/plutus-go) | Go API client for Plutus | Go | main |
| [polaris](https://github.com/Kieraya/polaris) | | TypeScript | release/production |
| [prava](https://github.com/Kieraya/prava) | | TypeScript | release/production |
| [prava-heimdall](https://github.com/Kieraya/prava-heimdall) | | Shell | release/production |
| [prava-monorepo](https://github.com/Kieraya/prava-monorepo) | | TypeScript | — |
| [prava-test-automation](https://github.com/Kieraya/prava-test-automation) | | Java | main |
| [prava-web](https://github.com/Kieraya/prava-web) | | TypeScript | main |
| [preprod](https://github.com/Kieraya/preprod) | Preprod env test for application (beta) | — | master |
| [product-support](https://github.com/Kieraya/product-support) | | — | master |
| [project-far](https://github.com/Kieraya/project-far) | | JavaScript | main |
| [proxy](https://github.com/Kieraya/proxy) | Simple Node.js based proxy server using gatekeeper | JavaScript | master |
| [pyapitest](https://github.com/Kieraya/pyapitest) | Python automated testing | Python | master |
| [pyscripts](https://github.com/Kieraya/pyscripts) | | Python | main |
| [raven](https://github.com/Kieraya/raven) | AMQP - Letters, Payloads and Replies Implementation | Java | master |
| [reactql](https://github.com/Kieraya/reactql) | Universal React+GraphQL starter kit | TypeScript | master |
| [recommendation-system](https://github.com/Kieraya/recommendation-system) | | Python | main |
| [refund-service](https://github.com/Kieraya/refund-service) | The refund processor for Furlenco | Java | master |
| [rent-to-own](https://github.com/Kieraya/rent-to-own) | Project for Rent To Own feature | Go | release/production |
| [reports](https://github.com/Kieraya/reports) | Report Generation Scripts | Python | master |
| [revenue-reporting](https://github.com/Kieraya/revenue-reporting) | | Jupyter Notebook | master |
| [reverse-proxy](https://github.com/Kieraya/reverse-proxy) | A Reverse Proxy for Kibana | JavaScript | master |
| [risk](https://github.com/Kieraya/risk) | | JavaScript | master |
| [rubeus](https://github.com/Kieraya/rubeus) | Furlenco's Internal Auth management system | Go | release/production |
| [safehouse](https://github.com/Kieraya/safehouse) | Furlenco's Upload Service | Ruby | master |
| [sample-configs](https://github.com/Kieraya/sample-configs) | Ordinary repo for holding sample configs | Shell | master |
| [scripts](https://github.com/Kieraya/scripts) | | — | master |
| [searchmeister](https://github.com/Kieraya/searchmeister) | Smarter Search Service for all consumer facing clients | JavaScript | release/production |
| [security-testing](https://github.com/Kieraya/security-testing) | Temporary repo for security static analysis | — | master |
| [segregation-prototype](https://github.com/Kieraya/segregation-prototype) | Prototype for segregation flow in WMS | Java | — |
| [self-serve-dashboard](https://github.com/Kieraya/self-serve-dashboard) | | TypeScript | release/staging |
| [serviceability](https://github.com/Kieraya/serviceability) | Serviceability | Java | production |
| [serviceability-go](https://github.com/Kieraya/serviceability-go) | Golang API client for Serviceability | Go | main |
| [shazam](https://github.com/Kieraya/shazam) | Safe and better HTTP to curl for Golang | Go | main |
| [sheldon](https://github.com/Kieraya/sheldon) | In-app help | Java | master |
| [sherlock](https://github.com/Kieraya/sherlock) | | JavaScript | master |
| [shopify-storefront](https://github.com/Kieraya/shopify-storefront) | Files used in Shopify storefront for Superpower | Liquid | main |
| [shrink-stage](https://github.com/Kieraya/shrink-stage) | | Python | master |
| [signature](https://github.com/Kieraya/signature) | Create Furlenco signature | HTML | master |
| [sms-go](https://github.com/Kieraya/sms-go) | Golang API client for SMS | Go | main |
| [spartacus](https://github.com/Kieraya/spartacus) | | — | master |
| [spider-web](https://github.com/Kieraya/spider-web) | Realtime recommendation engine | Go | master |
| [superset](https://github.com/Kieraya/superset) | Base image and config settings for Superset | Dockerfile | master |
| [swagger_ui_engine](https://github.com/Kieraya/swagger_ui_engine) | Include swagger-ui as Rails engine | JavaScript | master |
| [swaggerator](https://github.com/Kieraya/swaggerator) | | Ruby | master |
| [telecomms](https://github.com/Kieraya/telecomms) | | Go | main |
| [temp-3d-viewer](https://github.com/Kieraya/temp-3d-viewer) | | CSS | release/production |
| [tenure-computation](https://github.com/Kieraya/tenure-computation) | Python code for tenure and ARPU matrices for cohort analysis | Python | master |
| [termination-service](https://github.com/Kieraya/termination-service) | The service to manage terminations | Java | master |
| [test-automation](https://github.com/Kieraya/test-automation) | | Java | main |
| [test-postman](https://github.com/Kieraya/test-postman) | | — | main |
| [thorin](https://github.com/Kieraya/thorin) | Mobile UI serving app | JavaScript | release/production |
| [transporter](https://github.com/Kieraya/transporter) | Logistics Management | Ruby | master |
| [transporter-core](https://github.com/Kieraya/transporter-core) | | Ruby | main |
| [transporterui](https://github.com/Kieraya/transporterui) | | CSS | master |
| [treasury](https://github.com/Kieraya/treasury) | | Java | main |
| [tringer](https://github.com/Kieraya/tringer) | Phone Router For PODs | Ruby | master |
| [ugc](https://github.com/Kieraya/ugc) | | JavaScript | release/production |
| [ugc-2.0](https://github.com/Kieraya/ugc-2.0) | UGC for evolved 2.0 | JavaScript | release/production |
| [ugc-go](https://github.com/Kieraya/ugc-go) | | Go | master |
| [unlimtd_tto_diy](https://github.com/Kieraya/unlimtd_tto_diy) | MakeShift Solution to support UNLMTD TTO checkouts | TypeScript | main |
| [unlimtd_tto_diy_backend](https://github.com/Kieraya/unlimtd_tto_diy_backend) | | JavaScript | main |
| [unlimtd_tto_diy_frontend](https://github.com/Kieraya/unlimtd_tto_diy_frontend) | | TypeScript | main |
| [unlmtd](https://github.com/Kieraya/unlmtd) | Furlenco Unlmtd UI | TypeScript | release/production |
| [unlmtd-cart](https://github.com/Kieraya/unlmtd-cart) | | Go | main |
| [unlmtd-desktop-evolve](https://github.com/Kieraya/unlmtd-desktop-evolve) | | TypeScript | release/production |
| [unlmtd-evolve](https://github.com/Kieraya/unlmtd-evolve) | Furlenco Unlmtd UI (evolved) | TypeScript | release/production |
| [unlmtd-test-automation](https://github.com/Kieraya/unlmtd-test-automation) | | Java | main |
| [upselling](https://github.com/Kieraya/upselling) | | JavaScript | master |
| [url-shortner](https://github.com/Kieraya/url-shortner) | | JavaScript | main |
| [uriel](https://github.com/Kieraya/uriel) | Conveyor of messages | Go | release/production |
| [user-segment-async](https://github.com/Kieraya/user-segment-async) | | — | main |
| [utils](https://github.com/Kieraya/utils) | Utils library | Java | develop |
| [v2-shutter](https://github.com/Kieraya/v2-shutter) | | JavaScript | master |
| [valhalla](https://github.com/Kieraya/valhalla) | | Shell | staging |
| [vittie](https://github.com/Kieraya/vittie) | Payment SDK for Android client | Kotlin | master |
| [weekly-delivery-brief](https://github.com/Kieraya/weekly-delivery-brief) | LLSM — automated scrum-master: weekly delivery brief + daily nudge sweep | — | main |
| [wiki](https://github.com/Kieraya/wiki) | Wiki.js — modern and powerful wiki app on Node.js | — | dev |
| [wmsl-backup](https://github.com/Kieraya/wmsl-backup) | WMSL — abstraction layer for WMS implementations | Java | staging |
| [wms](https://github.com/Kieraya/wms) | Base repository for WMS | Java | master |
| [yoda](https://github.com/Kieraya/yoda) | Furlenco's Desktop Website | TypeScript | release/production |
