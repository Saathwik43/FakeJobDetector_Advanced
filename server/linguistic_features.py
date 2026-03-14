import re

def extract_features(text: str) -> dict:
    """Returns a dict of 10 boolean/numeric fraud signals."""
    if not text:
        text = ""
        
    text_lower = text.lower()
    words = text.split()
    word_count = len(words)
    
    # 1. has_salary_info
    salary_keywords = ['salary', 'lpa', '₹', '$', 'per month', 'annum']
    has_salary_info = any(kw in text_lower for kw in salary_keywords)
    
    # 2. has_company_profile
    has_company_profile = 'about company' in text_lower or 'company profile' in text_lower or 'about us' in text_lower
    
    # 3. description_too_short
    description_too_short = word_count < 100
    
    # 4. excessive_exclamation
    exclamation_count = text.count('!')
    excessive_exclamation = (exclamation_count / max(word_count, 1)) > 0.05
    
    # 5. excessive_capitals
    caps_words = sum(1 for w in words if w.isupper() and len(w) > 1)
    excessive_capitals = (caps_words / max(word_count, 1)) > 0.15
    
    # 6. has_raw_email
    has_raw_email = bool(re.search(r'[\w\.-]+@[\w\.-]+\.\w+', text))
    
    # 7. urgency_keywords
    urgency_kws = ["apply now", "urgent", "immediate", "guaranteed income", "no experience needed", "earn from home"]
    urgency_keywords = any(kw in text_lower for kw in urgency_kws)
    
    # 8. unrealistic_benefits
    unrealistic_kws = ["earn lakhs", "unlimited income", "be your own boss", "work 2 hours", "work from home and earn"]
    unrealistic_benefits = any(kw in text_lower for kw in unrealistic_kws)
    
    # 9. vague_location
    vague_kws = ["anywhere", "remote worldwide", "work from anywhere", "nationwide"]
    vague_location = any(kw in text_lower for kw in vague_kws)
    
    # 10. no_requirements
    req_kws = ["requirements", "qualifications", "experience", "skills", "ability to"]
    has_reqs = any(kw in text_lower for kw in req_kws)
    no_requirements = not has_reqs or word_count < 10
    
    fraud_flags = [
        not has_salary_info,
        not has_company_profile,
        description_too_short,
        excessive_exclamation,
        excessive_capitals,
        has_raw_email,
        urgency_keywords,
        unrealistic_benefits,
        vague_location,
        no_requirements
    ]
    
    return {
        "no_salary_info": not has_salary_info,
        "no_company_profile": not has_company_profile,
        "description_too_short": description_too_short,
        "excessive_exclamation": excessive_exclamation,
        "excessive_capitals": excessive_capitals,
        "has_raw_email": has_raw_email,
        "urgency_keywords": urgency_keywords,
        "unrealistic_benefits": unrealistic_benefits,
        "vague_location": vague_location,
        "no_requirements": no_requirements,
        "fraud_signal_count": sum(fraud_flags)
    }

def get_flag_labels(features: dict) -> list[str]:
    """Returns a list of the True flag keys."""
    return [k for k, v in features.items() if v is True and k != "fraud_signal_count"]
