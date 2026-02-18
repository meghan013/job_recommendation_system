import re
import fitz  # PyMuPDF
import docx
import spacy
from datetime import datetime

# Load English NLP model from spaCy
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    # If model is not available, use a basic approach
    nlp = None

# Extended skills database
SKILLS_DB = [
    # Programming Languages
    "Python", "Java", "C++", "C#", "JavaScript", "TypeScript", "Ruby", "PHP", "Go", "Rust", "Swift", "Kotlin",
    "SQL", "HTML", "CSS", "R", "MATLAB", "Scala", "Perl", "Shell", "Bash",

    # Frameworks & Libraries
    "Django", "Flask", "FastAPI", "Spring", "React", "Angular", "Vue.js", "Node.js", "Express.js",
    "jQuery", "Bootstrap", "Tailwind CSS", "TensorFlow", "PyTorch", "Keras", "Scikit-learn", "Pandas", "NumPy",

    # Tools & Platforms
    "AWS", "Azure", "GCP", "Docker", "Kubernetes", "Jenkins", "Git", "GitHub", "GitLab", "JIRA", "Confluence",
    "MongoDB", "PostgreSQL", "MySQL", "Redis", "Elasticsearch", "Firebase", "Heroku", "Linux", "Unix",

    # Methodologies & Concepts
    "Machine Learning", "Deep Learning", "Data Analysis", "Data Science", "Artificial Intelligence", "Computer Vision",
    "NLP", "Natural Language Processing", "Agile", "Scrum", "DevOps", "CI/CD", "Microservices", "REST API", "GraphQL",

    # Business & Soft Skills
    "Project Management", "Team Leadership", "Problem Solving", "Communication", "Analytical Thinking"
]

# Education keywords and patterns
EDU_KEYWORDS = [
    "B.Tech", "B.Sc", "B.E.", "Bachelor", "M.Tech", "M.Sc", "M.E.", "Master", "PhD", "Doctorate",
    "High School", "Intermediate", "Secondary", "Senior Secondary", "Diploma", "Certificate"
]


def extract_text_from_pdf(file_path):
    """Extract all text from a PDF file using PyMuPDF."""
    text = ""
    with fitz.open(file_path) as pdf:
        for page in pdf:
            text += page.get_text()
    return text


def extract_text_from_docx(file_path):
    """Extract all text from a DOCX file using python-docx."""
    doc = docx.Document(file_path)
    return "\n".join([para.text for para in doc.paragraphs])


def extract_contact_info(text):
    """Extract email, phone, and name from text."""
    # Email extraction
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    emails = re.findall(email_pattern, text)

    # Phone extraction (various formats)
    phone_patterns = [
        r'\+\d{1,3}[-.\s]?\(?\d{1,4}\)?[-.\s]?\d{1,4}[-.\s]?\d{1,9}',  # International
        r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}',  # US format
        r'\d{10}',  # Simple 10-digit
        r'\d{3}[-.\s]?\d{3}[-.\s]?\d{4}',  # With separators
    ]

    phones = []
    for pattern in phone_patterns:
        phones.extend(re.findall(pattern, text))

    # Name extraction
    name = ""
    lines = text.split('\n')
    if lines:
        # Try to extract name from first few lines
        for i in range(min(3, len(lines))):
            line = lines[i].strip()
            if line and not re.search(r'@|http|phone|resume|cv', line.lower()):
                if nlp:
                    doc = nlp(line)
                    for ent in doc.ents:
                        if ent.label_ == "PERSON":
                            name = ent.text
                            break
                else:
                    # Basic name extraction (first non-empty line that doesn't look like other fields)
                    if len(line.split()) <= 4 and not any(
                            keyword in line.lower() for keyword in ['email', 'phone', 'linkedin']):
                        name = line
                if name:
                    break

    return {
        "name": name.strip() if name else None,
        "email": emails[0] if emails else None,
        "phone": phones[0] if phones else None
    }


def extract_skills(text):
    """Extract skills based on SKILLS_DB with context awareness."""
    skills_found = []
    text_lower = text.lower()

    for skill in SKILLS_DB:
        skill_lower = skill.lower()
        # Look for skills as whole words
        if re.search(rf'\b{re.escape(skill_lower)}\b', text_lower):
            skills_found.append(skill)

    return list(set(skills_found))


def extract_education(text):
    """Extract education details with more context."""
    education_found = []
    lines = text.split('\n')

    for line in lines:
        line_lower = line.lower()
        for edu in EDU_KEYWORDS:
            if edu.lower() in line_lower:
                # Extract the entire education line for context
                education_found.append(line.strip())
                break

    # If no specific education found, return the keywords found
    if not education_found:
        for edu in EDU_KEYWORDS:
            if edu.lower() in text.lower():
                education_found.append(edu)

    return list(set(education_found))[:5]  # Limit to 5 most relevant


def extract_experience(text):
    """Extract years of experience from resume text."""
    # Look for patterns like "X years", "X+ years", "X yrs"
    experience_patterns = [
        r'(\d+)\+?\s*(?:years?|yrs?)(?:\s+of)?\s+experience',
        r'experience\s*:\s*(\d+)\+?\s*(?:years?|yrs?)',
        r'(\d+)\+?\s*(?:years?|yrs?)(?:\s+in)',
    ]

    for pattern in experience_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        if matches:
            try:
                return int(matches[0])
            except (ValueError, IndexError):
                continue

    return 0


def extract_certifications(text):
    """Find certifications mentioned in resume."""
    cert_patterns = [
        r'(?:certified in|certification in|certificate in)\s+([^.,]+)',
        r'([A-Z][A-Za-z\s]+?(?:certified|certification|certificate))',
        r'(?:AWS|Azure|Google Cloud)\s+[A-Za-z]+\s+(?:Certified|Certification)',
    ]

    certifications = []
    for pattern in cert_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        certifications.extend(matches)

    return list(set([cert.strip() for cert in certifications if len(cert.strip()) > 3]))


def parse_resume(uploaded_file):
    """Parse uploaded file and extract comprehensive information."""
    file_name = uploaded_file.name.lower()

    try:
        if file_name.endswith(".pdf"):
            # Read PDF directly from memory
            pdf_bytes = uploaded_file.read()
            with fitz.open(stream=pdf_bytes, filetype="pdf") as pdf:
                text = ""
                for page in pdf:
                    text += page.get_text()
        elif file_name.endswith(".docx"):
            # Read DOCX directly from memory
            doc = docx.Document(uploaded_file)
            text = "\n".join([para.text for para in doc.paragraphs])
            uploaded_file.seek(0)  # Reset file pointer after reading
        else:
            raise ValueError("Unsupported file format. Only PDF and DOCX are allowed.")

        # Extract various information
        contact_info = extract_contact_info(text)
        skills = extract_skills(text)
        education = extract_education(text)
        experience = extract_experience(text)
        certifications = extract_certifications(text)

        return {
            "contact_info": contact_info,
            "skills": skills,
            "education": education,
            "experience": experience,
            "certifications": certifications,
            "raw_text": text[:1000]  # First 1000 chars for debugging
        }
    except Exception as e:
        print(f"Error parsing resume: {str(e)}")
        return {
            "contact_info": {},
            "skills": [],
            "education": [],
            "experience": 0,
            "certifications": [],
            "raw_text": ""
        }