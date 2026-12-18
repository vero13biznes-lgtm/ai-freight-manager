# AI Freight Manager

Inteligentny system TMS + CRM dla firm spedycyjnych z AI jako cyfrowym spedytorem.

## 🎯 Wizja

System, który **sam wykonuje większość pracy spedytora**:
- Analizuje oferty transportowe (maile, giełdy, baza klientów)
- Liczy marżę **PRZED** przyjęciem zlecenia
- Dobiera najlepszy pojazd/przewoźnik z bazy
- Planuje trasę z kosztami (paliwo, opłaty, puste km)
- Generuje dokumenty (CMR, zlecenia transportowe)
- Monitoruje realizację i reaguje na wyjątki
- Człowiek **tylko zatwierdza** decyzje finansowe

## 🏗️ Architektura

```
┌─────────────────────────────────────────────────────────────┐
│                      FRONTEND (Next.js 14)                  │
│  Dashboard • Zlecenia • CRM • Flota • Mapa • Finanse • AI  │
└──────────────────────────┬──────────────────────────────────┘
                           │ HTTPS / REST API
┌──────────────────────────▼──────────────────────────────────┐
│                      BACKEND (FastAPI)                      │
│  Auth • CRM • Orders • Fleet • Routes • Docs • AI • Finance │
└──────────────────────────┬──────────────────────────────────┘
                           │
        ┌──────────────────┼──────────────────┐
        ▼                  ▼                  ▼
   ┌─────────┐        ┌─────────┐        ┌─────────┐
   │PostgreSQL│        │  OSRM   │        │   AI    │
   │ (Neon)  │        │ Routing │        │ Ollama/ │
   │         │        │         │        │ Groq    │
   └─────────┘        └─────────┘        └─────────┘
```

## 🛠️ Stack Technologiczny

| Warstwa | Technologia | Dlaczego |
|---------|-------------|----------|
| **Backend API** | FastAPI (Python 3.11+) | Szybki, nowoczesny, świetny do AI |
| **Baza danych** | PostgreSQL (Neon Free Tier) | Serverless, darmowy start, skaluje się |
| **ORM** | Prisma 8 | Type-safe, migracje, generate w build |
| **Frontend** | Next.js 14 + TypeScript + Tailwind | Vercel darmowy, SSR, dobre DX |
| **Mapa/Trasy** | Leaflet + OSRM | OpenStreetMap, brak limitów, darmowe |
| **Auth** | NextAuth v5 | Darmowy, bezpieczny, multi-tenant ready |
| **AI/LLM** | Ollama (lokalnie) + Groq (free tier) | 0 zł, prywatne, przełączalne modele |
| **Płatności** | Paddle | Merchant of Record - robi VAT, KYC, faktury |
| **Deploy** | Vercel (fra1) + Neon | Darmowy plan, Git push deploy |

## 📁 Struktura Projektu

```
ai-freight-manager/
├── backend/                 # FastAPI Backend
│   ├── app/
│   │   ├── api/v1/endpoints/   # REST API endpoints
│   │   ├── core/               # Config, security, database
│   │   ├── db/                 # Prisma client
│   │   └── main.py             # FastAPI app entry
│   ├── prisma/
│   │   ├── schema.prisma       # Database schema
│   │   └── prisma.config.ts    # Prisma 8 config
│   ├── requirements.txt
│   └── .env.example
├── frontend/                # Next.js 14 Frontend
│   ├── src/
│   │   ├── app/                # App Router pages
│   │   ├── components/         # React components
│   │   ├── lib/                # Utilities, API client
│   │   ├── store/              # Zustand stores
│   │   └── hooks/              # Custom hooks
│   ├── package.json
│   ├── tsconfig.json
│   ├── tailwind.config.ts
│   └── .env.example
├── prisma/                  # Shared Prisma schema (root)
└── README.md
```

## 🚀 Szybki Start

### Wymagania
- Python 3.11+
- Node.js 20+
- Docker (opcjonalnie: OSRM)
- Git

### 1. Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Skonfiguruj .env
cp .env.example .env
# Edytuj .env - wypełnij DATABASE_URL, JWT_SECRET, itp.

# Prisma
prisma generate
prisma db push

# Uruchom serwer
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend

```bash
cd frontend
npm install

# Skonfiguruj .env.local
cp .env.example .env.local
# Edytuj .env.local

# Uruchom dev server
npm run dev
```

### 3. Dostęp
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

## 🔑 Kluczowe Funkcje MVP

### CRM
- ✅ Klienci (zlecający) - historia stawek, kontakty, limity kredytowe
- ✅ Przewoźnicy (wykonywający) - oceny, ubezpieczenia, licencje, floty
- ✅ Pojazdy - rejestracja, typ, spalanie, GPS, przypisanie kierowcy
- ✅ Kierowcy - uprawnienia, ADR, karta tachograficzna, dostępność

### Zlecenia (Core)
- ✅ Tworzenie zleceń (manual / email parsed)
- ✅ Kalkulator marży (paliwo OSRM + opłaty + puste km + koszt przewoźnika)
- ✅ Planer tras (OSRM + Leaflet mapa, waypointy, koszty live)
- ✅ Przypisywanie przewoźnika/pojazdu/kierowcy
- ✅ Historia zdarzeń (audit trail)

### AI Dispatcher
- ✅ AI Margin Calculator - live w formularzu zlecenia
- ✅ AI Carrier Matcher - ranking 3 najlepszych opcji z uzasadnieniem
- ✅ AI Email Parser - tworzenie zlecenia z maila (TODO: wdrożenie)
- ✅ AI Route Planner - OSRM integration
- ✅ Owner Dashboard - KPI, alerty, AI insights

### Finanse
- ✅ Faktury sprzedaży/zakupu
- ✅ Rozliczanie zleceń
- ✅ Analiza marż (klient, przewoźnik, trasa, pojazd)

### Panel Właściciela
- ✅ KPI w czasie rzeczywistym
- ✅ Zlecenia zagrożone opóźnieniem
- ✅ Top klienci/trasy
- ✅ Alerty (przeglądy, ubezpieczenia, płatności)

## 🤖 AI - Poziomy Autonomii

| Poziom | Nazwa | Co robi AI | Co zatwierdza człowiek |
|--------|-------|------------|------------------------|
| 1 | **Asystent** | Analizuje, podpowiada, liczy | Wszystkie decyzje |
| 2 | **Wykonawca** | Przygotowuje wiadomości, dokumenty, trasy | Zatwierdza wysyłkę/dokument |
| 3 | **Operator** | Sam realizuje rutynowe procesy w limitach | Ustawia limity, wyjątki |
| 4 | **Autonomiczny Spedytor** | Sam szuka ładunków, negocjuje, zarządza | Tylko strategia, ryzyko |

**MVP = Poziom 1-2** (Asystent + Wykonawca).

## 💰 Model Biznesowy (SaaS)

| Plan | Cena/mies | Dla kogo |
|------|-----------|----------|
| **START** | 299 zł | Małe firmy 1-4 spedytorzy, podstawy |
| **BUSINESS** | 599 zł | Firmy 5-20 spedytorów, AI Dispatcher, mapa |
| **AUTONOMOUS** | 1 199 zł | Pełna autonomia AI, negocjacje, analityka |
| **ENTERPRISE** | Indywidualnie | Duże firmy, custom integracje, SLA |

## 🧪 Testowanie

```bash
# Backend
cd backend
pytest --cov=app --cov-report=html

# Frontend
cd frontend
npm run test
npm run test:watch
```

## 📦 Deploy na Produkcję

### Vercel (Frontend)
1. Push do GitHub (repo: `vero13biznes-lgtm/ai-freight-manager`)
2. Vercel Import → GitHub repo
3. Add Environment Variables (z `.env.example`)
4. Deploy → `https://ai-freight-manager.vercel.app`

### Neon (Database)
1. Create project na Neon.tech
2. Get connection string → `DATABASE_URL`
3. Run migrations: `prisma migrate deploy`

### Backend (Railway/Render/Fly.io)
- FastAPI działa na dowolnym PaaS z Python 3.11+
- Podaj `DATABASE_URL` i `JWT_SECRET`

## 🔒 Zabezpieczenia

- JWT tokens z HttpOnly cookies (NextAuth)
- Row-level security przez `tenantId` we wszystkich query
- Role-based access control (OWNER, MANAGER, DISPATCHER, DRIVER, ACCOUNTANT, VIEWER)
- Audit trail wszystkich zmian (`OrderEvent`)
- AI actions logging (`AiUsage`)

## 📋 Roadmap

### MVP (Tydzień 1-8) ✅
- [x] Specyfikacja i schemat bazy
- [x] Backend API (Auth, CRM, Orders, Fleet, Routes, Docs, Invoices, AI, Dashboard)
- [x] Frontend (Dashboard, Auth, UI components)
- [ ] Integracja Frontend ↔ Backend
- [ ] Testy E2E z EM Truck (pilot)

### Po Pilocie (Miesiąc 2-3)
- [ ] PWA dla kierowców
- [ ] Generowanie PDF (CMR, zlecenia) - WeasyPrint
- [ ] Email parsing (AI)
- [ ] Paddle billing + SaaS onboarding
- [ ] Multi-tenant UI

### Skalowanie (Miesiąc 4-6)
- [ ] Trans.eu API integration
- [ ] GPS/Telematyka webhooks
- [ ] KSeF integration
- [ ] AI Level 3 (Operator)
- [ ] Rynek: Czechy, Słowacja, Niemcy

## 🤝 Współpraca

1. Fork repo
2. Stwórz branch: `feature/nazwa-funkcji`
3. Commit changes
4. Push i Pull Request

## 📄 Licencja

Proprietary - Vero / Synthellect Enterprise AI

## 📞 Kontakt

- **Autor:** Kamil Fryczyński
- **Firma:** Vero (ex Synthellect Enterprise AI)
- **Email:** vero13biznes@gmail.com
- **GitHub:** vero13biznes-lgtm