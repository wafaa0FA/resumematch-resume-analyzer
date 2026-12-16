"""Built-in vocabulary. Edit freely; no external data needed."""

SKILLS = [
    # languages
    "python", "java", "javascript", "typescript", "c++", "c#", "go", "rust", "ruby", "php", "swift", "kotlin",
    "scala", "sql", "nosql", "bash", "powershell", "matlab", "html", "css",
    # frameworks
    "react", "angular", "vue", "node.js", "django", "flask", "fastapi", "spring", ".net", "rails",
    # cloud / devops
    "aws", "azure", "gcp", "docker", "kubernetes", "terraform", "ansible", "jenkins", "ci/cd", "github actions",
    "gitlab", "git", "linux", "unix", "devops", "sre", "monitoring", "prometheus", "grafana", "observability",
    "cloud computing",
    # data
    "postgresql", "mysql", "mongodb", "redis", "elasticsearch", "kafka", "rabbitmq", "spark", "hadoop", "airflow",
    "dbt", "snowflake", "bigquery", "pandas", "numpy", "scikit-learn", "tensorflow", "pytorch", "machine learning",
    "deep learning", "natural language processing", "computer vision", "data science", "data analysis",
    "data engineering", "data visualization", "etl", "statistics", "a/b testing", "tableau", "power bi", "excel",
    "looker",
    # engineering practice
    "rest api", "graphql", "microservices", "unit testing", "integration testing", "test automation", "selenium",
    "pytest", "junit", "agile", "scrum", "kanban", "jira", "confluence",
    # security
    "security", "cybersecurity", "penetration testing", "owasp",
    # business
    "project management", "stakeholder management", "product management", "roadmap", "sales", "marketing", "seo",
    "content marketing", "crm", "salesforce", "hubspot", "google analytics", "budgeting", "forecasting",
    "financial analysis", "accounting", "auditing", "compliance", "gdpr", "hipaa", "leadership", "mentoring",
    "communication", "customer service", "negotiation",
    # design
    "figma", "ux design", "ui design", "prototyping", "accessibility",
]

ALIASES = {
    "js": "javascript", "ts": "typescript", "py": "python", "golang": "go", "k8s": "kubernetes",
    "postgres": "postgresql", "mongo": "mongodb", "ml": "machine learning", "dl": "deep learning",
    "nlp": "natural language processing", "cicd": "ci/cd", "reactjs": "react", "nodejs": "node.js", "node": "node.js",
    "powerbi": "power bi", "sklearn": "scikit-learn", "restful": "rest api", "tf": "tensorflow",
}

STOPWORDS = set("""a an the and or but if then else of to in on at by for with from as is are was were be been being this that these those
it its we you they our your their will would can could should may might must shall do does did have has had not no yes
all any each every some such than too very also just more most other into over under about across per via within without
who whom whose which what when where why how up down out off again further once here there both few own same so""".split())

GENERIC = set("""experience experienced years year work working team teams role roles job position candidate candidates strong good great
excellent ability able skills skill knowledge understanding looking join company opportunity responsibilities requirements
required preferred plus including include etc ideal environment build building develop developing development using use used
new best high level related relevant demonstrated proven passion passionate fast paced seeking support supporting help helping
ensure ensuring business solutions solution""".split())
