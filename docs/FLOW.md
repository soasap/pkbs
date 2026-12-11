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
    LI -- forgot --> FP[Reset link by email<br/>1 hour, single use]:::visitor --> LI
    J --> AC{18+, new email,<br/>strong password?}:::visitor
    AC -- no --> J
    AC -- yes --> VE[Account made · confirm email]:::member
    VE --> ED[Profile in 8 steps + photos]:::member
    ED --> RQ{Required parts done<br/>and email confirmed?}:::member
    RQ -- no --> ED
    RQ -- yes --> PEN[Status: pending]:::team
    PEN --> AD{Admin checks}:::team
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
    UP -- paid --> TK
    TK -- yes --> CH[Full name, phone, email<br/>and chat for BOTH]:::conn
    CH --> CEL([Families meet · celebrations]):::money

    PV -.-> BL[Block: both vanish<br/>for each other]:::stop
    PV -.-> RP[Report]:::stop --> AQ{Admin reviews}:::team
    AQ -- suspend --> SU[Suspended<br/>all sessions ended]:::stop
    AQ -- dismiss --> OK[Closed]:::team

    LIVE -.-> ST[Settings]:::member
    ST --> S1[Change password<br/>other sessions logged out]:::member
    ST --> S2[Hide profile<br/>out of search, data kept]:::member
    ST --> S3[Delete account<br/>everything removed]:::stop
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

    SA[Super Admin · role 3]:::sup --> AD[Admins · role 2<br/>200, one area each]:::adm
    SA --> SW[Site switch<br/>pk_site_switch.live]:::sup
    SA --> MK[Make or remove Admin]:::sup
    SA --> AU[Audit log]:::log
    AD --> Q1[Profiles to check]:::q
    AD --> Q2[Photos to check]:::q
    AD --> Q3[Reports]:::q
    AD --> Q4[Members: find by email, name, PK no.]:::q
    AD --> Q5[Admins by area: tab per state]:::q
    Q1 --> A1[Approve / Reject with reason]:::act
    Q2 --> A2[Approve / Reject photo]:::act
    Q3 --> A3[Dismiss / Suspend member]:::act
    Q4 --> A4[Suspend / Reactivate]:::act
    A1 --> AU
    A2 --> AU
    A3 --> AU
    A4 --> AU
    MK --> AU
    A1 -. email .-> M([Member told the result]):::log
```
