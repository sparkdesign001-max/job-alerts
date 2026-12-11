"""What to search and what counts as a match. Edit freely."""

# ---- LinkedIn (public search, all US, entry/associate/internship levels)
LINKEDIN_QUERIES = [
    "clinical data analyst",
    "health informatics",
    "clinical informatics",
    "healthcare data analyst",
    "health data analyst",
    "healthcare analytics",
    "real world data",
    "OMOP",
    "FHIR analyst",
    "EHR data analyst",
    "population health analyst",
    "clinical research data analyst",
    "health informatics intern",
    "healthcare data science intern",
    "clinical data scientist",
    "clinical quality analyst",
]
LINKEDIN_QUERIES_PER_RUN = 6          # rotates through the list, so each query runs every ~30 min
LINKEDIN_WINDOW_SECONDS = 4 * 3600    # only postings from the last 4 hours

# ---- Company career boards (health tech, payers, pharma, health systems)
GREENHOUSE = [
    "flatironhealth", "tempus", "komodohealth", "oscar", "cityblockhealth", "devoted",
    "truveta", "datavant", "aledade", "includedhealth", "omadahealth", "hingehealth",
    "headway", "zocdoc", "carbonhealth", "verily", "innovaccer", "healthgorilla",
    "clarifyhealth", "arcadia", "lunajoint", "springhealth66", "ro", "maven",
    "garnerhealth", "particlehealth", "healthverity", "tebra", "evolenthealth",
    "modernhealth", "nomihealth", "signifyhealth", "sword", "pathai", "abcellera",
    "28andme", "23andme", "color", "natera", "guardanthealth", "grail",
]
LEVER = ["veeva", "nuvation", "lyrahealth", "wellframe", "nference", "ciitizen",
         "Owkin", "medable", "huma", "spring-health"]
ASHBY = ["commure", "abridge", "ambience", "nabla", "hippocratic-ai", "cohere-health",
         "tennr", "elation-health", "hims-and-hers", "candid-health", "zus-health", "medplum"]

# (Display name, Workday host, tenant, site)
WORKDAY = [
    ("Eli Lilly", "lilly.wd5.myworkdayjobs.com", "lilly", "LLY"),
    ("Elevance Health", "elevancehealth.wd1.myworkdayjobs.com", "elevancehealth", "ANT"),
    ("Humana", "humana.wd5.myworkdayjobs.com", "humana", "Humana_External_Career_Site"),
    ("CVS Health", "cvshealth.wd1.myworkdayjobs.com", "cvshealth", "CVS_Health_Careers"),
    ("Centene", "centene.wd5.myworkdayjobs.com", "centene", "Centene_External"),
    ("Cigna", "cigna.wd5.myworkdayjobs.com", "cigna", "cignacareers"),
    ("Cardinal Health", "cardinalhealth.wd1.myworkdayjobs.com", "cardinalhealth", "EXT"),
    ("Labcorp", "labcorp.wd1.myworkdayjobs.com", "labcorp", "External"),
    ("Pfizer", "pfizer.wd1.myworkdayjobs.com", "pfizer", "PfizerCareers"),
    ("Mass General Brigham", "massgeneralbrigham.wd1.myworkdayjobs.com", "massgeneralbrigham", "MGBExternal"),
    ("IQVIA", "iqvia.wd1.myworkdayjobs.com", "iqvia", "IQVIA"),
    ("Cleveland Clinic", "ccf.wd1.myworkdayjobs.com", "ccf", "ClevelandClinicCareers"),
    ("Medtronic", "medtronic.wd1.myworkdayjobs.com", "medtronic", "MedtronicCareers"),
    ("Indiana University", "indiana.wd5.myworkdayjobs.com", "indiana", "IU_Careers"),
]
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
    "senior", "sr", "lead", "principal", "staff", "manager", "director", "head of", "vp",
    "vice president", "chief", "architect", "iii", "iv", "registered nurse", "rn", "lpn",
    "physician", "pharmacist", "clearance", "ts sci", "phd required", "postdoc", "postdoctoral",
    "sales", "account executive", "recruiter", "faculty", "professor",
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
                "apac", "latam", "europe"]

MAX_ALERTS_PER_RUN = 12     # beyond this, one summary notification
FIRST_RUN_SEND = 5          # on the very first run, send the top N fresh LinkedIn matches
FORGET_AFTER_DAYS = 90
