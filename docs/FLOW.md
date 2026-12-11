# PKBS: how it works

The diagrams below are written in Mermaid. GitHub draws them automatically when you open this file,
and VS Code shows them with the "Markdown Preview Mermaid Support" extension.

## 1. A member's journey, step by step

```mermaid
flowchart TD
    classDef visitor fill:#fff3d6,stroke:#c9973b,color:#2b2024
    classDef member fill:#fbe4ea,stroke:#8a1538,color:#2b2024
    classDef team fill:#e3f3ea,stroke:#1f7a4d,color:#2b2024
    classDef money fill:#fff0c2,stroke:#b26b00,color:#2b2024
    classDef safe fill:#fbe4e2,stroke:#b3261e,color:#2b2024

    A([Visitor opens PKBS]):::visitor --> B[Join: who it is for, bride or groom,<br/>first name, date of birth, email, password]:::visitor
    B --> C{18 or over?<br/>Email new?<br/>Strong password?}:::visitor
    C -- no --> B
    C -- yes --> D[Account made<br/>Confirmation email sent]:::member
    D --> E[Fill the profile in 8 steps<br/>basics, location, career, family,<br/>lifestyle, horoscope, about, partner wishes]:::member
    E --> F[Add up to 6 photos<br/>location data removed<br/>choose who can see them]:::member
    F --> G{Required parts done<br/>and email confirmed?}:::member
    G -- no --> E
    G -- yes --> H[Send profile for checking]:::member
    H --> I{Admin checks<br/>profile and photos}:::team
    I -- needs a change --> J[Email: what to change]:::team --> E
    I -- approved --> K[Profile is live<br/>Email: your matches are waiting]:::team
    K --> L[Matches: they fit my wishes<br/>AND I fit theirs]:::member
    K --> M[Search with filters<br/>age, state, religion, language,<br/>education, diet, residency]:::member
    L --> N[Open a profile<br/>first name + initial only]:::member
    M --> N
    N --> O[Send interest with a short note<br/>Free: 5 a day, Premium: unlimited]:::member
    O --> P{They answer}:::member
    P -- decline --> Q[Closed quietly<br/>no reason shown]:::member
    P -- accept --> R[Connected<br/>photos for accepted members open]:::member
    R --> S{Is at least one<br/>of the two Premium?}:::money
    S -- no --> T[Upgrade to Premium<br/>Stripe, monthly or yearly]:::money --> S
    S -- yes --> U[Full name, phone, email<br/>and chat open for BOTH]:::member
    U --> V([Families talk and meet]):::member

    N -.-> W[Block: both disappear for each other]:::safe
    N -.-> X[Report: goes to the admin team]:::safe
    X -.-> Y{Admin decides}:::team
    Y -- suspend --> Z[Account stopped<br/>all sessions ended]:::safe
    Y -- dismiss --> Y2[Report closed]:::team
```

## 2. Who can see what

```mermaid
flowchart LR
    classDef all fill:#fff3d6,stroke:#c9973b
    classDef conn fill:#fbe4ea,stroke:#8a1538
    classDef prem fill:#fff0c2,stroke:#b26b00
    V1[Logged-out visitor]:::all --> V1a[Home, safety, plans only.<br/>No profiles at all]
    M1[Logged-in member]:::all --> M1a[Approved profiles of the other gender<br/>First name + initial, age, city, career<br/>Photos if set to 'all members']
    C1[Connected: both accepted]:::conn --> C1a[Photos set to 'accepted members']
    P1[Connected + one of them Premium]:::prem --> P1a[Full name, phone, email, chat]
    A1[Admin / Super Admin]:::all --> A1a[Everything, for checking.<br/>Every action is written in the audit log]
```

## 3. The database: tables and their links

Every line is a real foreign key, so the database itself refuses broken links.
Deleting an account removes everything about it automatically (cascade);
reports and the audit log are kept for safety, with the member link cleared.

```mermaid
erDiagram
    pk_users ||--|| pk_profiles : "has one"
    pk_users ||--o{ pk_photos : "up to 6"
    pk_users ||--o{ pk_interests : "sends"
    pk_users ||--o{ pk_interests : "receives"
    pk_users ||--o{ pk_messages : "writes"
    pk_users ||--o{ pk_shortlist : "keeps"
    pk_users ||--o{ pk_blocks : "blocks"
    pk_users ||--o{ pk_views : "views"
    pk_users |o--o{ pk_reports : "reports or is reported"
    pk_users |o--o{ pk_audit : "admin actions"

    pk_users {
        id bigint PK
        email varchar UK
        password_hash varchar "scrambled"
        role smallint "1 member 2 admin 3 super"
        plan varchar "free or premium"
        session_version int "raise to log out everywhere"
    }
    pk_profiles {
        user_id bigint PK,FK
        status varchar "draft pending approved rejected"
        gender varchar "Woman or Man"
        birth_date date
        photo_visibility varchar "members accepted hidden"
        pref_x various "partner wishes"
    }
    pk_photos {
        id bigint PK
        user_id bigint FK
        status varchar "pending approved"
        data mediumblob "private, never a public file"
    }
    pk_interests {
        id bigint PK
        from_id bigint FK
        to_id bigint FK "never the same as from_id"
        status varchar "sent accepted declined"
    }
    pk_messages {
        id bigint PK
        from_id bigint FK
        to_id bigint FK
        body varchar
    }
    pk_reports {
        id bigint PK
        reporter_id bigint FK "cleared if deleted"
        target_id bigint FK "cleared if deleted"
        status varchar "open action dismissed"
    }
```

## 4. Where things run

```mermaid
flowchart LR
    classDef box fill:#fffaf3,stroke:#8a1538
    U[Phone or computer]:::box -->|HTTPS| R[Render web service<br/>gunicorn + Flask]:::box
    R -->|SSL| D[(Aiven MySQL<br/>pkbs database)]:::box
    R -->|emails| E[Resend]:::box
    R -->|payments| S[Stripe]:::box
    G[GitHub soasap/pkbs]:::box -->|push = deploy| R
```

## 5. The whole life cycle: every path a visitor and member can take

Picture: [5_full_lifecycle.png](5_full_lifecycle.png)

```mermaid
flowchart TD
    classDef visitor fill:#fbf1dc,stroke:#c9a15a,color:#3a2520
    classDef member fill:#f7e1e4,stroke:#7d1f2c,color:#3a2520
    classDef team fill:#e2eedf,stroke:#2f5a2a,color:#3a2520
    classDef conn fill:#dceaea,stroke:#173f3f,color:#3a2520
    classDef money fill:#fbe3d6,stroke:#b8441f,color:#3a2520
    classDef stop fill:#f6d9d6,stroke:#b3261e,color:#3a2520

    SW{Site switch<br/>pk_site_switch.live}:::team
    SW -- FALSE --> CS([Coming Soon page<br/>admins can still sign in]):::visitor
    SW -- TRUE --> V([Visitor: home page]):::visitor
    V --> J[Join<br/>for me / son / daughter / relative]:::visitor
    V --> LI[Log in]:::visitor
    LI -- 8 wrong tries in 15 min --> RL[Wait 15 minutes]:::stop
    LI -- ok --> LE[Login place recorded<br/>for the login map]:::team
    LI -- forgot --> FP[Reset link by email<br/>1 hour, single use]:::visitor --> LI
    J --> AC{18+, new email,<br/>strong password?}:::visitor
    AC -- no --> J
    AC -- yes --> RT{Email seen before?<br/>pk_departed hash}:::team
    RT -- left while suspended --> NO[Join refused]:::stop
    RT -- left before --> RF[Welcome back<br/>returned_from kept]:::team --> VE
    RT -- new --> VE[Account made · confirm email<br/>join place recorded]:::member
    VE --> ED[Profile in 8 steps + photos]:::member
    ED --> RQ{Required parts done<br/>and email confirmed?}:::member
    RQ -- no --> ED
    RQ -- yes --> MM[Matchmaker assigned<br/>same city, else same state]:::team --> PEN[Status: pending]:::team
    PEN --> AD{Matchmaker checks profile}:::team
    AD -- reject + reason --> REJ[Status: rejected<br/>email says what to fix]:::stop --> ED
    AD -- approve --> LIVE[Status: approved<br/>visible to the other side]:::team

    LIVE --> MT[Matches<br/>both sides' wishes fit]:::member
    LIVE --> SE[Search with filters]:::member
    LIVE --> GO[Go to PK number]:::member
    LIVE --> WV[Who viewed me]:::money
    WV -- free --> UP
    MT --> PV[Open a profile<br/>view is recorded]:::member
    SE --> PV
    GO --> PV
    PV --> SL[Shortlist]:::member
    PV --> SI{Send interest}:::conn
    SI -- free and 5 sent today --> UP[Plans: Premium<br/>monthly or yearly]:::money
    SI -- ok --> IN[Interest: sent]:::conn
    IN -- sender withdraws --> WD[Removed]:::conn
    IN -- they decline --> DC[Declined, closed quietly]:::conn
    IN -- they accept --> AC2[Accepted: connected<br/>'accepted-only' photos open]:::conn
    AC2 --> TK{At least one<br/>of the two Premium?}:::money
    TK -- no --> UP
    UP -- subscribe --> HV[Schedule a day with the matchmaker]:::team --> VIS{Home visit in person<br/>meets parents · photos<br/>checks community, job, family<br/>visit log}:::team
    VIS -- all true --> PAID[Premium opens<br/>Verified badge]:::money
    VIS -- not true --> FIX[Told what to fix · no charge]:::stop
    PAID --> TK
    TK -- yes --> CH[Full name, phone, email<br/>and chat for BOTH]:::conn
    CH --> CEL([Families meet · celebrations]):::money

    PV -.-> BL[Block: both vanish<br/>for each other]:::stop
    PV -.-> RP[Report]:::stop --> AQ{Admin reviews}:::team
    AQ -- suspend --> SU[Suspended<br/>all sessions ended]:::stop
    AQ -- dismiss --> OK[Closed]:::team

    LIVE -.-> ST[Settings]:::member
    ST --> S1[Change password<br/>other sessions logged out]:::member
    ST --> S2[Hide profile<br/>out of search, data kept]:::member
    ST --> S3[Delete account<br/>with a reason]:::stop --> DP[Private history row<br/>no name, email as hash]:::team
```

## 6. One interest, from sent to talking

Picture: [6_interest_states.png](6_interest_states.png)

```mermaid
stateDiagram-v2
    direction LR
    classDef sent fill:#dceaea,stroke:#173f3f,color:#3a2520
    classDef yes fill:#e2eedf,stroke:#2f5a2a,color:#3a2520
    classDef no fill:#f6d9d6,stroke:#b3261e,color:#3a2520
    classDef talk fill:#fbe3d6,stroke:#b8441f,color:#3a2520

    [*] --> Sent: A sends interest (A's profile approved, A within daily limit, not blocked)
    Sent --> [*]: A withdraws
    Sent --> Declined: B declines
    Sent --> Accepted: B accepts
    Declined --> [*]: closed, A cannot send again
    Accepted --> Waiting: neither is Premium
    Accepted --> Talking: A or B is Premium
    Waiting --> Talking: either one buys Premium
    Talking --> Waiting: Premium ends for both
    Accepted --> Closed: block or account deleted
    Talking --> Closed: block or account deleted
    Waiting --> Closed: block or account deleted
    Closed --> [*]

    class Sent sent
    class Accepted yes
    class Declined no
    class Closed no
    class Waiting talk
    class Talking talk
```

## 7. What Admins and the Super Admin do

Picture: [7_admin_work.png](7_admin_work.png). Every action lands in the audit log.

```mermaid
flowchart LR
    classDef sup fill:#f7e1e4,stroke:#7d1f2c,color:#3a2520
    classDef adm fill:#e2eedf,stroke:#2f5a2a,color:#3a2520
    classDef q fill:#dceaea,stroke:#173f3f,color:#3a2520
    classDef act fill:#fbe3d6,stroke:#b8441f,color:#3a2520
    classDef log fill:#fbf1dc,stroke:#c9a15a,color:#3a2520

    SA[Super Admin · role 3]:::sup --> SW[Site switch<br/>pk_site_switch.live]:::sup
    SA --> MG[Matchmaker management<br/>search Pelli Peddalu]:::sup
    MG --> MK[Make / remove Matchmaker<br/>members moved to another]:::act
    MG --> GG[Give / take<br/>login-place search]:::act
    SA --> DL[Members who left<br/>private history]:::log
    SA --> AU[Audit log]:::log
    SA --> MP[Login map<br/>green pins = matchmakers<br/>dots = members]:::q
    SA --> AD[Matchmakers · role 2<br/>one per city / state]:::adm
    GG -. allowed .-> AD
    AD --> MP
    AD --> CM[Customer management<br/>name with *, age from-to,<br/>gender, state, community,<br/>logged in from]:::q
    AD --> MY[My members<br/>tied by city, then state]:::q
    AD --> Q1[Profiles to check]:::q
    AD --> Q2[Photos to check]:::q
    AD --> Q3[Reports]:::q
    AD --> Q4[Videos and selfies to check<br/>✔ Photo verified]:::q
    CM --> BK[Tick boxes: bulk<br/>suspend / reactivate]:::act
    CM --> CL[📞 / 🎥 Call a person<br/>Jitsi room, no numbers]:::act
    MG --> CL
    CL --> AU
    CM --> LOG[Customer log on the profile<br/>visit · call · note · concern<br/>customer never sees it]:::act
    LOG -- Ask Super Admin to validate --> VQ[To validate queue]:::sup
    CM --> HVS[Mark home visit done<br/>gold seal on profile]:::act
    CM --> ARR[Arrange pellichupulu<br/>email both families]:::act
    CM --> RC[Call references<br/>confirmed / not reached]:::act
    AD --> EV[Plan meetups<br/>add wedding services]:::act
    AD --> CAL[Visit calendar<br/>open times, see bookings]:::act
    AD --> STC[Check success stories<br/>publish]:::act
    AD --> VB[Businesses: approve,<br/>verify after visit, feature]:::act
    VQ --> AU
    CL -. Join call bar .-> M
    MY --> BK
    Q1 --> A1[Approve / Reject with reason]:::act
    Q2 --> A2[Approve / Reject photo]:::act
    Q3 --> A3[Dismiss / Suspend member]:::act
    MK --> AU
    GG --> AU
    BK --> AU
    A1 --> AU
    A2 --> AU
    A3 --> AU
    A1 -. email .-> M([Member told the result]):::log
```

## 9. Behind the scenes: how everything connects

Picture: [9_behind_the_scenes.png](9_behind_the_scenes.png). From Suresh's laptop to GitHub, Render and the live site,
and every outside service the site talks to. Secrets never travel through GitHub.

```mermaid
flowchart LR
    classDef lap fill:#fbf1dc,stroke:#c9a15a,color:#3a2520
    classDef git fill:#dceaea,stroke:#173f3f,color:#3a2520
    classDef ren fill:#f7e1e4,stroke:#7d1f2c,color:#3a2520
    classDef db fill:#e2eedf,stroke:#2f5a2a,color:#3a2520
    classDef ext fill:#fbe3d6,stroke:#b8441f,color:#3a2520
    classDef ppl fill:#ffffff,stroke:#7d1f2c,color:#3a2520

    subgraph LAP[Suresh's laptop]
        CODE[Code in VS Code<br/>app/ templates/ static/]:::lap
        ENV[.env secrets<br/>never in git]:::lap
        LDB[(pkbs_local.db<br/>SQLite test data)]:::lap
        TEST[pytest · wsgi.py preview<br/>load_test_data · remove_test_data]:::lap
        PIC[make_photos.py<br/>theme pictures]:::lap
        DOC[build_requirements_pdf.py<br/>this PDF]:::lap
        SWS[site_switch.py on/off --live]:::lap
    end
    CODE --> TEST --> LDB
    ENV -.-> TEST
    PIC -- prompt + key --> GAI[Google AI Studio<br/>Gemini images]:::ext
    GAI -- pictures --> CODE
    TEST -- test DB --> TDB[(Aiven MySQL<br/>pkbs_test)]:::db
    CODE -- git push<br/>no secrets --> GH[GitHub<br/>soasap/pkbs]:::git
    GH -- auto deploy --> RB[Render build<br/>pip install]:::ren
    RB --> WEB[Render web service<br/>gunicorn + Flask]:::ren
    RENV[Render Environment<br/>secret keys]:::ren -.-> WEB
    WEB -- SSL + ca.pem --> PDB[(Aiven MySQL<br/>pkbs live)]:::db
    SWS -- live = TRUE / FALSE --> PDB

    USER([Visitor / member<br/>phone or computer]):::ppl -- HTTPS --> WEB
    MM([Matchmaker / Super Admin]):::ppl -- HTTPS --> WEB
    WEB -- 1 site switch check<br/>2 login + CSRF check<br/>3 page --> USER
    WEB -- login place --> GEO[GeoLite2 map file<br/>city / state]:::ext
    WEB -- verify, reset,<br/>approval emails --> RES[Resend email]:::ext --> INBOX([Member's inbox]):::ppl
    WEB -- checkout --> STR[Stripe payments]:::ext
    CRON[Render Cron Job 7 AM<br/>send_daily_matches.py]:::ren -- Today's 5 --> PDB
    CRON -. email .-> RES
    USER -. installs app (PWA)<br/>bell · Today's 5 .-> WEB
    WEB -- random room name --> JIT[Jitsi meet.jit.si<br/>voice / video calls]:::ext
    MM -. call in new tab .-> JIT
    USER -. join call .-> JIT
    STR -- webhook: paid --> WEB
```

## 10. Every path a member can take: pages and what can be done on each

Picture: [10_user_paths.png](10_user_paths.png). Boxes are pages; the lines say what the person does to move on.

```mermaid
flowchart TD
    classDef pub fill:#fbf1dc,stroke:#c9a15a,color:#3a2520
    classDef mem fill:#f7e1e4,stroke:#7d1f2c,color:#3a2520
    classDef find fill:#dceaea,stroke:#173f3f,color:#3a2520
    classDef talk fill:#fbe3d6,stroke:#b8441f,color:#3a2520
    classDef set fill:#e2eedf,stroke:#2f5a2a,color:#3a2520
    classDef stop fill:#f6d9d6,stroke:#b3261e,color:#3a2520

    subgraph PUB[Anyone]
        HOME[Home<br/>four scenes · log in box]:::pub
        HOW[How it works]:::pub
        INFO[Safety · Privacy · Terms]:::pub
        JOIN[Join<br/>for me / son / daughter / relative]:::pub
        LOGIN[Log in]:::pub
        FORGOT[Forgot password → Reset link]:::pub
        VER[Confirm email link]:::pub
    end
    HOME --> HOW & INFO & JOIN & LOGIN
    LOGIN -- forgot --> FORGOT --> LOGIN
    JOIN -- email sent --> VER --> MY

    LOGIN -- member --> MY[My page<br/>next step · counts · tips]:::mem
    LOGIN -- matchmaker --> ADM([Matchmaker pages<br/>see B7]):::set

    MY --> EDIT[Profile in 8 steps<br/>basics · about · location · education<br/>career · family · lifestyle · partner wishes]:::mem
    MY --> PH[Photos<br/>add up to 6 · main photo · who can see]:::mem
    MY --> VID[My video<br/>30 seconds · matchmaker checks]:::mem
    MY --> SELF[Selfie check<br/>✔ Photo verified · selfie deleted]:::mem
    MY --> T5[Today's 5<br/>new matches each morning · email]:::find
    MY --> BELL[🔔 Bell<br/>interests · accepted · messages]:::talk
    MY --> APP[Get the app<br/>add to phone home screen]:::set
    T5 --> VIEW
    BELL --> INT & MSG
    EDIT --> SUB[Submit for checking<br/>matchmaker approves or asks to fix]:::mem
    PH --> SUB

    MY --> MAT[Matches<br/>both sides' wishes fit]:::find
    MY --> SEA[Search<br/>age · height · state · religion · tongue]:::find
    MY --> GO[Go to PK number]:::find
    MY --> VIS[Who viewed me<br/>Premium]:::find
    MY --> SL[Shortlist]:::find
    MAT & SEA & GO & VIS & SL --> VIEW[A profile<br/>details · photos · video · % match<br/>kundli 36 gunas · seals]:::find

    VIEW -- save --> SL
    VIEW -- send interest --> INT[Interests<br/>received · sent]:::talk
    VIEW -- block --> BLK[Blocked list<br/>unblock]:::stop
    VIEW -- report --> REP[Report form<br/>goes to matchmakers]:::stop
    INT -- accept / decline / withdraw --> INT
    INT -- accepted --> MSG[Messages<br/>chat · full contact]:::talk
    MSG -- neither is Premium --> PLAN[Plans<br/>monthly / yearly · Stripe]:::talk
    INT -- 5 a day used --> PLAN
    PLAN -- subscribe --> VISIT[Pick a visit day<br/>matchmaker visits home,<br/>meets parents, checks details]:::talk
    VISIT -- verified + paid --> MSG
    PLAN --> BILL[Manage billing<br/>cancel · card]:::talk

    MY --> SET[Settings]:::set
    SET --> PW[Change password<br/>other devices logged out]:::set
    SET --> HIDE[Hide / show profile]:::set
    SET --> DEL[Delete account<br/>reason · private history kept]:::stop
    MY --> OUT[Log out]:::set --> HOME
    RING([Matchmaker calling:<br/>Join call bar on every page]):::talk -. join .-> CALL[Voice / video call<br/>in a new tab, no numbers]:::talk
    MY --> REF[References<br/>two family elders]:::set
    MY --> PC[Pellichupulu card<br/>arranged by matchmaker]:::talk
    MY --> BV[Book home visit<br/>from matchmaker's calendar]:::talk
    MY --> SS[Share our success story<br/>partner agrees]:::talk
    HOME --> STO[Success stories<br/>first names only]:::pub
    SET --> PAR[Parents' login<br/>look and shortlist only]:::set
    HOME -. logged in .-> MEET[Meetups by state<br/>say how many are coming]:::find
    HOME -. logged in .-> SERV[Wedding services<br/>verified seal, stars, reviews]:::find
    HOME --> VJ[For wedding businesses<br/>ask to be listed]:::pub
```
