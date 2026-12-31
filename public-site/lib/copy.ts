// Centralized Slovak UI copy.
//
// Tone: professional, trustworthy, clear, business-oriented, not exaggerated.
//
// Mandated phrasings (do not change without a good reason):
//   • "návrh názvu pre novú spoločnosť" — never "existujúca firma"
//   • "predbežné posúdenie"             — never "garantovaná dostupnosť"
//   • "doména a brand koncept"          — never just "doména na predaj"

export const SITE = {
  name: "Company Name Builder",
  tagline: "Pripravené názvy a brand koncepty pre vašu novú s.r.o.",
};

export const LEGAL_NOTE_SHORT =
  "Predbežné posúdenie, nie garantovaná dostupnosť. Pred zápisom novej s.r.o. odporúčame finálne overenie obchodného mena v Obchodnom registri SR.";

export const LEGAL_NOTE_LONG =
  "Tento balík predstavuje návrh názvu pre novú spoločnosť spolu s doménou a brand konceptom. Súčasťou je predbežné posúdenie, nie garantovaná dostupnosť obchodného mena. Pred zápisom novej s.r.o. je potrebné finálne overenie v Obchodnom registri SR. Nie sme právna ani registračná služba.";

export const HOME = {
  hero: {
    headline: "Pripravené názvy a brand koncepty pre vašu novú s.r.o.",
    sub: "Každý balík obsahuje návrh názvu spoločnosti, doménu, slogan, vizuálnu identitu, landing page a PDF prezentáciu. Predbežne posúdené tak, aby ste sa mohli sústrediť na podnikanie.",
    primaryCta: "Prezrieť marketplace",
    secondaryCta: "Premium krátke názvy",
  },
  featured: {
    title: "Vybrané balíky",
    seeAll: "Všetky názvy",
  },
};

export const MARKETPLACE = {
  title: "Marketplace názvov spoločností",
  intro:
    "Návrhy názvov pre novú slovenskú s.r.o. — každý s doménou a brand konceptom. Vyhľadávajte podľa odvetvia, štýlu alebo ceny.",
  filters: {
    search: "Hľadať názov alebo doménu",
    priceFrom: "Cena od",
    priceTo: "Cena do",
    style: "Štýl",
    domainAvailable: "Iba s voľnou doménou",
    invalid: "Skontrolujte zadané filtre. Cenu zadajte napríklad ako 12,50 alebo 12.50.",
    submit: "Filtrovať",
  },
  empty: "Žiadne balíky nezodpovedajú zadaným filtrom. Skúste rozšíriť kritériá.",
};

export const CATEGORY_LABELS: Record<string, string> = {
  "it-softver": "IT a softvér",
  "stavebnictvo": "Stavebníctvo",
  "ecommerce": "E-commerce",
  "reality": "Reality",
  "consulting": "Consulting",
  "uctovnictvo": "Účtovníctvo",
  "wellness-beauty": "Wellness a beauty",
  "gastro": "Gastro",
  "logistika": "Logistika",
  "eko-bio": "Eko a bio",
  "premium-skratky": "Premium krátke názvy",
  "3-pismenove": "3-písmenkové názvy",
};

export const CATEGORY_DESCRIPTIONS: Record<string, string> = {
  "it-softver":
    "Krátke, technologicky znejúce názvy pre softvérové štúdiá, SaaS produkty a IT služby.",
  "stavebnictvo":
    "Solídne mená pre stavebné firmy, projekčné kancelárie a remeselné prevádzky.",
  "ecommerce":
    "Zapamätateľné názvy pre online obchody a D2C značky pripravené na rýchly štart.",
  "reality":
    "Dôveryhodné názvy pre realitné kancelárie, developerov a správu nehnuteľností.",
  "consulting":
    "Profesionálne názvy pre poradenské, strategické a manažérske spoločnosti.",
  "uctovnictvo":
    "Solídne a stabilné názvy pre účtovné kancelárie a daňové poradenstvo.",
  "wellness-beauty":
    "Elegantné názvy pre salóny, spa štúdiá a beauty značky.",
  "gastro":
    "Charakterné názvy pre reštaurácie, kaviarne a catering.",
  "logistika":
    "Spoľahlivé názvy pre prepravu, sklady a kuriérske služby.",
  "eko-bio":
    "Prirodzene znejúce názvy pre eko, bio a udržateľné značky.",
  "premium-skratky":
    "Krátke, prémiové názvy pre holdingy a investičné spoločnosti.",
  "3-pismenove":
    "Trojpísmenkové skratky vhodné pre prémiové značky a holdingy.",
};

export const PACKAGE_CARD = {
  ctaView: "Pozrieť balík",
  ctaInquire: "Mám záujem",
  badgeSold: "Predané",
  badgeReserved: "Rezervované",
};

export const DOMAIN_STATUS_LABELS: Record<string, string> = {
  owned: "vo vlastníctve, pripravené na prevod",
  available: "voľne dostupná na registráciu",
  reserved: "rezervovaná",
  sold: "predaná",
  unknown: "nepotvrdené, vyžaduje overenie",
};

export const PACKAGE_DETAIL = {
  badgeSold: "Predané",
  badgeReserved: "Rezervované",
  ctaInquire: "Mám záujem",
  ctaPdf: "Stiahnuť prezentáciu (PDF)",
  sections: {
    why: "Prečo tento koncept funguje",
    industries: "Vhodné odvetvia",
    brand: "Brand koncept",
    domain: "Doména a brand koncept",
    idealFor: "Pre koho je balík vhodný",
    visual: "Vizuálna identita",
    visualPalette: "Farebná paleta",
    visualFont: "Typografia",
    visualLogo: "Návrh loga",
    included: "Čo balík obsahuje",
    legal: "Predbežné posúdenie a právne upozornenie",
  },
  domainStatusLabel: "Stav domény",
  fontFallback: "Inter (odporúčaný základ)",
  logoFallback: "Vizuál loga bude doplnený podľa zvoleného brandu.",
};

export const LEAD_FORM = {
  title: "Mám záujem o tento balík",
  intro:
    "Napíšte nám, čo o balíku potrebujete vedieť. Odpovieme obvykle do jedného pracovného dňa.",
  legalNote:
    "Tento balík je návrh názvu pre novú spoločnosť, doména a brand koncept — predbežné posúdenie, nie garantovaná dostupnosť. Pred zápisom novej s.r.o. je potrebné finálne overenie v Obchodnom registri SR.",
  labels: {
    name: "Meno a priezvisko",
    email: "E-mail",
    phone: "Telefón (nepovinné)",
    company: "Firma alebo projekt (nepovinné)",
    offer: "Vaša ponuka v € (nepovinné)",
    message: "Doplňujúca správa",
  },
  gdpr:
    "Súhlasím so spracovaním osobných údajov za účelom kontaktu vo veci tohto balíka. Údaje použijeme výlučne na komunikáciu s vami.",
  submit: "Odoslať záujem",
  submitting: "Odosielam…",
  thankYou: {
    title: "Ďakujeme za záujem.",
    body: "Vašu správu sme prijali. Kolega sa vám ozve obvykle do jedného pracovného dňa na uvedený e-mail.",
    reminder:
      "Pripomíname, že balík predstavuje návrh názvu, doménu a brand koncept pre novú spoločnosť. Pred zápisom novej s.r.o. je potrebné finálne overenie obchodného mena v Obchodnom registri SR.",
  },
  unavailable: {
    title: "Tento balík momentálne nie je dostupný.",
    body: "Balík predstavuje návrh názvu pre novú spoločnosť, doménu a brand koncept. Aktuálne ho nemôžeme ponúknuť — pozrite si ďalšie pripravené názvy alebo nás kontaktujte priamo.",
    cta: "Pozrieť ďalšie názvy",
  },
};

export const SEO = {
  siteDescription:
    "Marketplace pripravených názvov spoločností s doménou a brand konceptom pre novú slovenskú s.r.o. Predbežné posúdenie, nie garantovaná dostupnosť.",
  marketplaceTitle: (siteName: string) => `Marketplace názvov spoločností — ${siteName}`,
  marketplaceDescription:
    "Návrhy názvov pre novú slovenskú s.r.o. s doménou a brand konceptom. Predbežné posúdenie, nie garantovaná dostupnosť.",
  categoryTitle: (label: string, siteName: string) =>
    `${label} — návrhy názvov spoločností | ${siteName}`,
  categoryFallbackDescription: (label: string) =>
    `Pripravené názvy spoločností v kategórii ${label}.`,
  packageTitle: (company: string, suffix: string, domain: string) =>
    `${company} ${suffix} — návrh názvu pre novú spoločnosť a doména ${domain}`,
  packageFallbackDescription: (company: string) =>
    `Pripravený návrh názvu, doména a brand koncept pre novú s.r.o. ${company}.`,
};

export const PACKAGE_DETAIL_BODY = {
  domainExplainer:
    "Doména je súčasťou balíka spolu s návrhom názvu a brand konceptom. Pred zápisom novej s.r.o. odporúčame predbežné posúdenie potvrdiť v Obchodnom registri SR.",
};

export const FOOTER = {
  disclaimer:
    "Company Name Builder nie je právna ani registračná služba. Balíky obsahujú návrh názvu, doménu a brand koncept s predbežným posúdením; finálne overenie obchodného mena je potrebné vykonať v Obchodnom registri SR pred zápisom novej s.r.o.",
  rights: "© Company Name Builder. Všetky práva vyhradené.",
};

export const NAV = {
  marketplace: "Marketplace",
  itSoftware: "IT a softvér",
  ecoBio: "Eko a bio",
  premium: "Premium krátke",
};
