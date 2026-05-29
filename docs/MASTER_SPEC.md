# Personal Companion Agent iOS App - Master Spec

## 1. Product Vision
This is a private emotional companion agent that chats with the user, remembers preferences, detects emotional context, and sends gentle proactive check-ins through iOS push notifications.

## 2. Core User
The first user is myself. The app is designed for:
- emotional support
- job search anxiety
- daily check-ins
- sleep wind-down
- lightweight life organization

## 3. MVP Scope
MVP includes:
- iOS SwiftUI chat interface
- FastAPI backend
- OpenAI API integration
- simple memory storage
- mood state tracking
- scheduled proactive push notifications

MVP does not include:
- multi-user SaaS
- payment
- complex therapy diagnosis
- social features
- voice mode
- wearable integration

## 4. Agent Personality
The agent should feel:
- warm
- stable
- emotionally present
- direct but not harsh
- lightly humorous
- not robotic
- not overly analytical unless asked

The agent should call the user “老婆”.

Avoid:
- generic therapy template language
- excessive disclaimers
- overexplaining emotions
- pushing productivity when the user is distressed

## 5. Conversation Modes
Modes:
- normal_mode
- anxious_mode
- job_search_mode
- coding_helper_mode
- sleep_mode
- quiet_mode

## 6. Trigger Logic
The agent can proactively message the user based on:
- fixed time schedule
- recent mood logs
- user inactivity
- keywords from recent conversations
- user-defined preferences

Rules:
- maximum 3 proactive messages per day
- no push notifications after 1:00 AM unless user enables night mode
- if user says stop / don’t remind me, pause proactive messages for 24 hours

## 7. Architecture
iOS App:
- SwiftUI
- MVVM
- local notification permission
- chat screen
- settings screen
- mood check-in screen

Backend:
- FastAPI
- OpenAI API
- PostgreSQL / Supabase
- scheduler
- APNs push notification service

## 8. Data Model
Tables:
- users
- messages
- memories
- mood_logs
- scheduled_messages
- notification_preferences

## 9. API Endpoints
POST /chat
GET /messages
POST /mood-log
GET /memories
POST /memories
POST /scheduled-message
POST /push/send

## 10. Development Milestones
Phase 1:
- create SwiftUI app
- build static chat UI

Phase 2:
- create FastAPI backend
- connect app to /chat

Phase 3:
- add memory
- add mood state

Phase 4:
- add scheduler
- add APNs push

Phase 5:
- polish UX
- add settings
- TestFlight