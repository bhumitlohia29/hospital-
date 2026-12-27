"""Rule-based fallback + Gemini prompt builder."""
import re


def detect_language(text):
    # Devanagari range => Hindi
    if re.search(r'[\u0900-\u097F]', text or ''):
        return 'hi'
    return 'en'


def rule_based_answer(query, doctors, services, pending_count):
    q = (query or '').lower()
    lang = detect_language(query)

    # Doctor availability
    if any(w in q for w in ['available', 'kab', 'schedule', 'timing', 'uplabdh']):
        if doctors:
            top = doctors[:3]
            names = ', '.join([f"{d['name']} ({d['specialization']})" for d in top])
            return f"Available doctors: {names}. Use the booking form to reserve."
        return "No doctors found."

    # Specialization search
    for d in doctors:
        if d['specialization'].lower() in q:
            match = [x for x in doctors if x['specialization'].lower() in q][:3]
            names = ', '.join([m['name'] for m in match])
            return f"{d['specialization']} specialists: {names}."

    # Experience / profile
    if any(w in q for w in ['experience', 'qualification', 'rating', 'anubhav']):
        if doctors:
            d = doctors[0]
            return (f"{d['name']}: {d.get('experience_years', 0)} years of experience, "
                    f"qualification: {d.get('qualifications', '')}, rating: {d.get('rating', 5)}.")
    # Price
    if any(w in q for w in ['price', 'cost', 'fee', 'kimat', 'daam', 'paisa', 'charge']):
        if services:
            items = ', '.join([f"{s['name']} ₹{s['price']}" for s in services[:5]])
            return f"Service prices: {items}."
        return "Price list will be updated soon."

    # SOS
    if any(w in q for w in ['ambulance', 'emergency', 'sos', 'accident']):
        return "For an emergency, press the SOS button or open the /sos/ page."

    # Appointment status
    if any(w in q for w in ['mera appointment', 'my appointment', 'kab hai']):
        if pending_count is not None:
            return f"You have {pending_count} pending appointments. Check the dashboard."
        return "Please log in to see your appointments."

    # Booking intent
    if any(w in q for w in ['book', 'appointment', 'kal', 'tomorrow', 'slot']):
        return "To book an appointment, choose a doctor, date, and time slot, then submit the form on the home page."

    # Default FAQ
    return "I am the hospital assistant. Ask about doctors, appointments, prices, or emergencies."


def build_gemini_prompt(doctors_data, services_data, user_context, user_query):
    return f"""
You are a hospital assistant chatbot. Answer in clear English.

Available Doctors:
{doctors_data}

Services:
{services_data}

User Context: {user_context}

User Query: {user_query}

Answer concisely (max 3 sentences). If query is about booking, provide booking link / and about emergency provide /sos/.
"""
