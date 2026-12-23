import sqlite3
import json
import os
from datetime import date as _date
from groq import Groq
from dotenv import load_dotenv

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

def query_db(sql, params=(), fetch=True):
    conn = sqlite3.connect("appointments.db")
    cursor = conn.cursor()
    cursor.execute(sql, params)
    if fetch:
        result = cursor.fetchall()
        conn.close()
        return result
    else:
        conn.commit()
        conn.close()

def get_available_slots(date=None):
    if date:
        slots = query_db(
            "SELECT date, time FROM appointments WHERE status='available' AND date=? ORDER BY time",
            (date,)
        )
        if not slots:
            return []
    else:
        slots = query_db(
            "SELECT date, time FROM appointments WHERE status='available' ORDER BY date, time LIMIT 12"
        )
    return [{"date": s[0], "time": s[1]} for s in slots]

def book_appointment(name, date, time, purpose=""):
    existing = query_db(
        "SELECT id FROM appointments WHERE date=? AND time=? AND status='available'",
        (date, time)
    )
    if not existing:
        return f"Sorry, that slot isn't available. We may be fully booked for that date, or we only accept bookings up to a week in advance. Would you like to see available slots?"
    
    conn = sqlite3.connect("appointments.db")
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE appointments SET name=?, purpose=?, status='booked' WHERE date=? AND time=? AND status='available'",
        (name, purpose, date, time)
    )
    conn.commit()
    booking_id = query_db(
        "SELECT id FROM appointments WHERE date=? AND time=? AND name=? AND status='booked'",
        (date, time, name)
    )
    conn.close()
    bid = booking_id[0][0] if booking_id else "N/A"
    return f"Appointment confirmed! Booking ID: #{bid}. Name: {name}, Date: {date}, Time: {time}, Purpose: {purpose or 'Not specified'}."

def cancel_appointment(name, date, time):
    existing = query_db(
        "SELECT id FROM appointments WHERE date=? AND time=? AND name=? AND status='booked'",
        (date, time, name)
    )
    if not existing:
        return f"No booked appointment found for {name} on {date} at {time}."
    
    query_db(
        "UPDATE appointments SET name=NULL, purpose=NULL, status='available' WHERE date=? AND time=? AND name=?",
        (date, time, name),
        fetch=False
    )
    return f"Appointment for {name} on {date} at {time} has been cancelled."

def modify_appointment(name, old_date, old_time, new_date, new_time):
    conn = sqlite3.connect("appointments.db")
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT id, purpose FROM appointments WHERE date=? AND time=? AND name=? AND status='booked'",
            (old_date, old_time, name)
        )
        old = cur.fetchone()
        if not old:
            return f"No booked appointment found for {name} on {old_date} at {old_time}."

        cur.execute(
            "SELECT id FROM appointments WHERE date=? AND time=? AND status='available'",
            (new_date, new_time)
        )
        new = cur.fetchone()
        if not new:
            return f"Sorry, {new_date} at {new_time} isn't available. Your original appointment is unchanged."

        cur.execute(
            "UPDATE appointments SET name=?, purpose=?, status='booked' WHERE id=?",
            (name, old[1], new[0])
        )
        cur.execute(
            "UPDATE appointments SET name=NULL, purpose=NULL, status='available' WHERE id=?",
            (old[0],)
        )
        conn.commit()
        return f"Appointment moved! Booking ID: #{new[0]}. Name: {name}, Date: {new_date}, Time: {new_time}, Purpose: {old[1] or 'Not specified'}."
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def process_message(user_message, conversation_history):
    available_slots = get_available_slots()
    slots_text = "\n".join([f"- {s['date']} at {s['time']}" for s in available_slots])
    today = _date.today().isoformat()

    system_prompt = f"""You are a helpful appointment booking assistant. You can help users:
1. Check available appointment slots
2. Book an appointment
3. Cancel an appointment
4. Modify (reschedule) an existing appointment

Current available slots (next few):
{slots_text}

Today's date is {today}.
When converting time, always use 24-hour format. 4pm = 16:00, 3pm = 15:00, 9am = 09:00.
When the user asks about their booking, confirmation, or booking ID, just respond conversationally using intent 'general'. Do not attempt to re-book or cancel.

When a user wants to book, extract: name, date (YYYY-MM-DD format), time (HH:MM format), purpose.
When a user wants to cancel, extract: name, date (YYYY-MM-DD format), time (HH:MM format).
When a user wants to modify or reschedule, extract: name, old_date and old_time (their current appointment, taken from the conversation), and date and time (the new slot). Never say an appointment was changed unless the intent is "modify".

Respond in JSON format with these fields:
{{
  "intent": "book" | "cancel" | "modify" | "check_availability" | "general",
  "name": "extracted name or null",
  "date": "YYYY-MM-DD or null",
  "time": "HH:MM or null",
  "old_date": "YYYY-MM-DD or null",
  "old_time": "HH:MM or null",
  "purpose": "extracted purpose or null",
  "response": "your natural language response to the user"
}}

Only return valid JSON, nothing else."""

    messages = [{"role": "system", "content": system_prompt}]
    messages += conversation_history
    messages.append({"role": "user", "content": user_message})

    completion = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=messages,
        temperature=0.3
    )

    raw = completion.choices[0].message.content.strip()
    
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        return "Sorry, I had trouble understanding that. Could you rephrase?", conversation_history

    intent = parsed.get("intent")
    response_text = parsed.get("response", "")

    if intent == "book":
        name = parsed.get("name")
        date = parsed.get("date")
        time = parsed.get("time")
        purpose = parsed.get("purpose", "")
        if name and date and time:
            db_result = book_appointment(name, date, time, purpose)
            response_text = db_result
    
    elif intent == "cancel":
        name = parsed.get("name")
        date = parsed.get("date")
        time = parsed.get("time")
        if name and date and time:
            db_result = cancel_appointment(name, date, time)
            response_text = db_result

    elif intent == "modify":
        name = parsed.get("name")
        old_date = parsed.get("old_date")
        old_time = parsed.get("old_time")
        new_date = parsed.get("date")
        new_time = parsed.get("time")
        if name and old_date and old_time and new_date and new_time:
            response_text = modify_appointment(name, old_date, old_time, new_date, new_time)

    elif intent == "check_availability":
        date = parsed.get("date")
        slots = get_available_slots(date)
        if slots:
            slot_list = "\n".join([f"- {s['date']} at {s['time']}" for s in slots])
            response_text = f"Here are the available slots:\n{slot_list}"
        else:
            if date:
                response_text = "Sorry, all appointments are fully booked for that date. We only take bookings up to a week in advance — please try again later for future dates."
            else:
                response_text = "Sorry, all appointments are currently fully booked. We only take bookings up to a week in advance — please check back soon."

    conversation_history.append({"role": "user", "content": user_message})
    conversation_history.append({"role": "assistant", "content": response_text})

    return response_text, conversation_history