"""What to search and what counts as a match. Edit freely."""

# ---- LinkedIn (public search, all US, entry/associate/internship levels)
# LinkedIn levels: 1 internship, 2 entry, 3 associate, 4 mid-senior
LINKEDIN_EXPERIENCE = "1,2,3,4"
# Every scan runs all of these (OR-combined so it stays a handful of requests), newest first,
# paging until results run out. Running every term every scan keeps alerts close to posting time.
LINKEDIN_QUERIES = [
    '"clinical data analyst" OR "healthcare data analyst" OR "health data analyst" OR "EHR data analyst" OR "clinical research data analyst"',
    '"health informatics" OR "clinical informatics" OR "informatics analyst" OR OMOP OR FHIR',
    '"healthcare analytics" OR "real world data" OR "real world evidence" OR "population health analyst" OR "clinical quality analyst"',
    '"clinical data scientist" OR "health data scientist" OR "healthcare data science intern" OR "health informatics intern"',
]
LINKEDIN_PAGES = 3                    # 10 results per page
LINKEDIN_WINDOW_SECONDS = 2 * 3600    # only postings from the last 2 hours

# ---- Company career boards (health tech, payers, pharma, health systems)
GREENHOUSE = [
    "flatironhealth", "komodohealth", "oscar",
    "truveta", "omadahealth",
    "zocdoc",
    "garnerhealth", "healthverity", "tebra",
    "modernhealth", "pathai", "abcellera",
    "natera",
]
LEVER = ["veeva", "lyrahealth"]
ASHBY = ["commure", "abridge", "nabla",
         "tennr", "hims-and-hers", "zus-health"]

# ---- Company career sites to watch: (Company name, search results URL)
# Paste a search URL from the company's own careers page. Works with Phenom-powered sites
# (like careers.lilly.com) and Greenhouse / Lever / Ashby job board links.
CUSTOM_SITES = [
    ("Eli Lilly", "https://careers.lilly.com/us/en/search-results?keywords=clinical%20data"),
    ("Eli Lilly", "https://careers.lilly.com/us/en/search-results?keywords=data%20analyst"),
    ("Eli Lilly", "https://careers.lilly.com/us/en/search-results?keywords=informatics"),
    ("Eli Lilly", "https://careers.lilly.com/us/en/search-results?keywords=intern%20data"),
]
CUSTOM_SITE_PAGES = 3   # 10 results per page

# Workday career sites block GitHub's servers (HTTP 429), so they are off. These employers
# (Elevance, Humana, CVS, Cigna, ...) still show up through LinkedIn.
# Format: (Display name, Workday host, tenant, site)
WORKDAY = []
WORKDAY_QUERIES = ["data analyst", "informatics", "intern data"]

# ---- Matching (job title based)
# Any of these in the title = strong match.
TITLE_STRONG = [
    "clinical data", "health data", "healthcare data", "health informatics", "clinical informatics",
    "informatics analyst", "informatics specialist", "informaticist", "informatics intern",
    "healthcare analyst", "healthcare analytics", "health analytics", "clinical analyst",
    "clinical quality analyst", "quality data analyst", "population health", "real world data",
    "real world evidence", "rwd", "rwe", "outcomes research", "health outcomes", "omop", "fhir",
    "interoperability analyst", "ehr analyst", "emr analyst", "ehr data", "clinical research data",
    "research data analyst", "clinical data scientist", "health data scientist",
    "biomedical informatics", "medical data", "health economics", "epidemiology analyst",
    "clinical reporting analyst", "health information analyst", "public health analyst",
    "public health data", "clinical analytics", "pharmacy data analyst", "claims data analyst",
]
# These only count when the employer looks health related.
TITLE_GENERIC = [
    "data analyst", "data scientist", "analytics analyst", "business intelligence analyst",
    "bi analyst", "reporting analyst", "research analyst", "quality analyst", "data intern",
    "analytics intern", "data science intern", "machine learning intern", "statistical analyst",
    "biostatistician", "statistical programmer", "data quality analyst", "etl developer",
    "analytics engineer", "research assistant", "research associate",
]
TITLE_EXCLUDE = [
    # Senior/Sr and level III titles are allowed (Thejas asked for senior roles, 2026-12-16).
    "lead", "principal", "staff", "manager", "director", "head of", "vp",
    "vice president", "chief", "architect", "iv", "registered nurse", "rn", "lpn",
    "physician", "pharmacist", "clearance", "ts sci", "phd required", "postdoc", "postdoctoral",
    "sales", "leader", "strategy", "marketing", "account executive", "recruiter", "faculty", "professor",
]
HEALTH_COMPANY_HINTS = [
    "health", "medical", "medicine", "clinic", "hospital", "pharma", "bio", "care", "therapeut",
    "dental", "genomic", "diagnostic", "life science", "lilly", "humana", "cigna", "optum",
    "unitedhealth", "elevance", "anthem", "centene", "cvs", "aetna", "kaiser", "mayo", "epic",
    "cerner", "oracle health", "iqvia", "labcorp", "quest", "university", "research", "cancer",
    "children", "insurance", "blue cross", "bcbs", "medic", "nih", "cdc", "va ", "veterans",
]

US_STATE_CODES = ["AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA", "HI", "ID", "IL",
                  "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT",
                  "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI",
                  "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY", "DC"]
US_STATE_NAMES = ["Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado",
                  "Connecticut", "Delaware", "Florida", "Georgia", "Hawaii", "Idaho", "Illinois",
                  "Indiana", "Iowa", "Kansas", "Kentucky", "Louisiana", "Maine", "Maryland",
                  "Massachusetts", "Michigan", "Minnesota", "Mississippi", "Missouri", "Montana",
                  "Nebraska", "Nevada", "New Hampshire", "New Jersey", "New Mexico", "New York",
                  "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon", "Pennsylvania",
                  "Rhode Island", "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah",
                  "Vermont", "Virginia", "Washington", "West Virginia", "Wisconsin", "Wyoming",
                  "Boston", "San Francisco", "Chicago", "Indianapolis", "Seattle", "Atlanta"]
NON_US_HINTS = ["canada", "toronto", "vancouver", "india", "bangalore", "bengaluru", "hyderabad",
                "pune", "london", "united kingdom", "uk", "ireland", "germany", "berlin", "france",
                "paris", "spain", "netherlands", "poland", "portugal", "mexico", "brazil",
                "singapore", "australia", "sydney", "japan", "israel", "philippines", "emea",
                "apac", "latam", "europe", "asia", "taiwan", "taipei", "china", "korea", "seoul",
                "hong kong", "vietnam", "malaysia", "thailand", "indonesia", "switzerland", "sweden",
                "denmark", "italy", "belgium", "austria", "argentina", "colombia", "chile", "costa rica",
                "dubai", "uae", "saudi", "south africa", "new zealand", "barcelona", "madrid", "munich",
                "amsterdam", "dublin", "warsaw", "lisbon", "tokyo", "montreal", "ontario", "quebec"]

MAX_ALERTS_PER_RUN = 12     # beyond this, one summary notification
FIRST_RUN_SEND = 5          # on the very first run, send the top N fresh LinkedIn matches
FORGET_AFTER_DAYS = 90

# ---- Job pages (GitHub Pages) and Claude
PAGES_BASE_URL = "https://sparkdesign001-max.github.io/job-alerts"
# Each browser saves its own Claude project link on the page ("Set my Claude project"),
# so Thejas's laptop opens his Claude and Aiswarya's opens hers. This is only a fallback
# for browsers with nothing saved; if empty, they get a new Claude chat with the prompt filled in.
CLAUDE_PROJECT_URL = ""
