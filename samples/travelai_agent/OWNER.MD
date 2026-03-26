<h1 align="center">Travel AI Concierge Agent Build with Agent SDK Update 3</h1>

This hackathon implementation demonstrates the use of Agent SDK combined with UI Widgets to streamline a new user experience for Travelers, The agent
mimicks the notion of having a personal Travel agent , who can service all the travel needs

## Core Functionality 

The root agent have all these sub-agents to help assist in navigating the complex vacation planning for consumers.

- 🏭 **Inspiration Agent** .  This agent mimics your own travel blogger recommendations , along with unique place insights by aggregating information using google places , reviews etc
  - Vacation Recommender Agent - Show as Carousell in Chat Interface
  - Point of Interest Recommendations Agent based on the Destination Selected
- 🧱 **Planning Agent** This mimics dream vacation itinerary builder, flight bookings ( though i simulated the flight booking function call).
  - Flight Price Discovery Agent
  - Trip Planner Agent
  - Weather Agent
- ♻  **Booking Agent** Helps with Reservation confirmation , payment processing and on demand offers using imagen 3 
  - Confirm Reservation
  - Payment & Custom Offers Digital Agent

![Agent Blue Print](resources/Agent_Overview.png)

![Agent Session Screenshot](resources/agent_session.png)


## Features Tested

- 🏭 **Basic Agent SDK Functionality** .  
- 🧱 **Advanced Features** AgentTool with input and output , along with function calling , Context propagation among other agents .
- ♻  **Extra Extension** Added FastAPI Stream Service for ReactUI integration for Enhanced UI flow.


## Bug / Features Submitted

- [Special Characters in Agent Instructions](https://b.corp.google.com/issues/378898113)  
- [OnFinish Hooks](https://b.corp.google.com/issues/378890778)
- [3rd Party UI Integrations](https://b.corp.google.com/issues/378890773)
- [Distributed Context](https://b.corp.google.com/issues/379289919)

## Demo Links

- [Demo](https://drive.google.com/file/d/1rguPB7cowz84Q3TM2re-_ZxcgVwTsdO5/view?usp=drive_link&resourcekey=0-yVz6OwhnDAUatZ2bc88m9g)

![Demo Screenshot](resources/chatbot_ui_enhanced_screen1.png)
![Demo Screenshot](resources/chatbot_ui_enhanced_screen2.png)
![Demo Screenshot](resources/chatbot_ui_enhanced_screen4.png)






## Team

This is submitted and authored by Arun Santhanagopalan ([asanthan@google.com](mailto:asanthan@google.com)), 



