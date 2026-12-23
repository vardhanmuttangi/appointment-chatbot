# Appointment Booking Chatbot

A conversational chatbot that handles appointment booking, cancellation, rescheduling, and availability checks through natural language.

## How it works
1. User sends a free-text message (e.g. "Book me an appointment on Friday at 3pm")
2. Groq (openai/gpt-oss-120b) extracts intent (book/cancel/modify/check) and slot details (name, date, time)
3. A SQLite database is queried or updated based on the intent
4. A natural language confirmation is returned to the user

## Features
- Book appointments by name, date, time, and purpose
- Cancel existing bookings
- Check available slots for a specific date
- Reschedule bookings: moving to a new slot is done in a single database transaction, so the old slot is only released if the new one is available (the booking gets the new slot's ID)
- Multi-turn conversation with context memory
- Web-based chat interface

## Stack
- Groq / openai/gpt-oss-120b — intent understanding and response generation
- SQLite — appointment database
- Flask — web chat interface
- python-dotenv — environment variable management

## Setup

1. Create and activate a virtual environment
2. Install dependencies: pip install groq flask python-dotenv
3. Create a .env file with your GROQ_API_KEY
4. Run python database.py once to initialise the database with slots for the next 7 days (running it again after that will not refresh the dates)
5. Run python app.py and open http://127.0.0.1:5000