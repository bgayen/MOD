import logging
import os
import random
import time

import pytest
from dotenv import load_dotenv
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

logger = logging.getLogger("selenium.webdriver.remote.remote_connection")
logger.setLevel(logging.WARNING)

load_dotenv()

web_client_url = os.environ.get("APPLICATION_URL")  # 'https://127.0.0.1:4848'
test_username = os.environ.get("TEST_USERNAME")
test_password = os.environ.get("TEST_PASSWORD")


def sign_into_app(driver):
    """
    Signs into the Defence Gateway using credentials
    found in the environment variables
    """
    driver.get(web_client_url)
    time.sleep(2)  # Give the browser opportunity to load

    # If there is an HTTPS warning and you're running locally
    # Accept the risk
    if (
        "127.0.0.1" in driver.current_url
        and "Your connection is not private" in driver.page_source
    ):
        advanced_btn = driver.find_element(By.ID, "details-button")
        advanced_btn.click()
        time.sleep(1)

        proceed_btn = driver.find_element(By.ID, "proceed-link")
        proceed_btn.click()
        time.sleep(1)

    # We signed in to the app's url, but should have been redirected
    assert "https://oauth2-pre.dgw-dev.mod.uk/" in driver.current_url

    # We've been redirected to DGW
    username_input = driver.find_element(By.ID, "maincontent_txtUsername")
    username_input.send_keys(test_username)
    time.sleep(1)

    password_input = driver.find_element(By.ID, "maincontent_txtPassword")
    password_input.send_keys(test_password)
    time.sleep(1)

    # Click Loging
    button = driver.find_element(By.ID, "maincontent_butLogin")
    button.click()
    time.sleep(2)

    # We're asked to send an authentication email to our
    # dummy user, so we need to click that too
    button = driver.find_element(By.ID, "butRenewEmail")
    button.click()
    time.sleep(4)

    # we should have been directed back to our app
    assert web_client_url in driver.current_url


def ask_question(driver, question):
    input_form = driver.find_element(By.ID, "chat-input")
    input_form.send_keys(question)
    time.sleep(1)

    # hit enter
    input_form.send_keys(Keys.ENTER)
    time.sleep(5)


def create_simple_search(driver):
    input_question = "What is a good test question for an AI powered chatbot?"

    ask_question(driver, input_question)

    # Check results
    results = driver.find_elements(By.CLASS_NAME, "chat-bot-message")
    # We should have exactly 1 result card
    assert len(results) == 1

    # That result should have some text in it
    first_result = results[0]
    assert len(first_result.text) > 0

    ask_question(driver, "Answer that question then, please")

    # Check results
    results = driver.find_elements(By.CLASS_NAME, "chat-bot-message")
    # We should have exactly 2 result cards
    assert len(results) == 2

    # That result should have some text in it
    next_result = results[1]
    print(next_result.text)
    assert len(next_result.text) > 0


def check_database():
    """Checks whether a question and response has been successfully
    added to the database
    """
    pass


def set_style(driver, style="styles-daic-light"):
    settings_btn = driver.find_element(By.ID, "btn-settings")
    settings_btn.click()
    time.sleep(1)

    style_options_btn = driver.find_element(
        By.ID, "settings-option-title-style-preferences"
    )
    style_options_btn.click()
    time.sleep(1)

    style_btn = driver.find_element("xpath", f'//div[@theme="{style}"]')
    style_btn.click()
    time.sleep(2)

    background = driver.find_element(By.ID, "chat-messages-container")
    if style == "styles-daic-light":
        assert (
            background.value_of_css_property("background-color")
            == "rgba(255, 255, 255, 1)"
        )
    elif style == "styles-daic-dark":
        assert (
            background.value_of_css_property("background-color") == "rgba(12, 6, 20, 1)"
        )


def test_basic_search(driver):
    """
    As a user I want to be able to run a search from the home page
    In order to do this I will:
        -   Navigate to the MoD-GPT Home Page
        -   Sign in
        -   Create a search
        -   Check that results are received

    NB: Whether the response makes sense is a difficult problem to
    automate, and will be left for user acceptance
    """
    # region test implimentation

    # Sign in to app
    sign_into_app(driver)

    # create simple search
    create_simple_search(driver)

    # endregion


def test_opening_historic_searches(driver):
    """
    As a user I want to be able to open my old searches
    that I have run at any time in the past.
    In order to do this I will:
        -   Navigate to the MoD-GPT Home Page
        -   Sign in
        -   Select one of the DAIC themes / styles
        -   Check that my previous options are shown
        -   Click on one
        -   Check that some messages are returned
    """
    # region test implimentation
    sign_into_app(driver)

    # need to be in light or dark mode, not GDS
    style = random.choice(["styles-daic-light", "styles-daic-dark"])
    set_style(driver, style=style)

    # Check results
    results = driver.find_elements(By.CLASS_NAME, "previous-chat")
    assert len(results) > 0

    # Click one of the previous chats
    previous_chat = random.choice(results)
    previous_chat.click()
    time.sleep(5)

    # Check that some messages are displayed on screen
    historic_messages = driver.find_elements(By.CLASS_NAME, "chat-bot-message")
    assert len(historic_messages) > 0
    # endregion


@pytest.fixture
def driver():
    service = Service()
    options = webdriver.ChromeOptions()

    # Quiet down logging
    options.add_experimental_option("excludeSwitches", ["enable-logging"])

    driver = webdriver.Chrome(service=service, options=options)
    driver.maximize_window()

    return driver
