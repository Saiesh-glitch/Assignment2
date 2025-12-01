This program automates the process of logging into Gmail, composing an email, and sending it to a fixed recipient using credentials and message content entered through the command prompt.
How to Run
Install dependencies:
pip install selenium webdriver-manager
Run the agent: python email_agent.py
When prompted, enter:

Your Gmail ID
Your Gmail password (hidden input)
Email subject
Email body (finish with an empty line)
Notes
The program uses Selenium to open Gmail, log in using your credentials, and automatically open a compose window.

The recipient email is fixed as required by the assignment.

If Gmail shows security or verification prompts, complete them manually in the opened browser. The agent will continue the send flow afterward.
