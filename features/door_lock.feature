# features/door_lock.feature
# BCM Door Lock SWC Validation
# Simulates AUTOSAR Application SWC behaviour via virtual CAN bus
# Equivalent to your dSPACE HIL test cases at JLR!

Feature: BCM Door Lock SWC Validation
  As a HIL Test Automation Engineer
  I want to validate BCM Door Lock Application SWC behaviour
  So that I can ensure correct signal flow through AUTOSAR layers

  Background:
    Given the BCM ECU is powered on
    And the vehicle is stationary with speed 0 kmh

  # ── Test Case 1 ───────────────────────────────────────────────
  Scenario: Door lock button pressed - all outputs correct
    When the door lock button is pressed
    Then the door status should be LOCKED
    And the horn should beep once
    And the interior light should be OFF

  # ── Test Case 2 ───────────────────────────────────────────────
  Scenario: Door unlock when vehicle is stationary
    Given the door is currently LOCKED
    When the door unlock button is pressed
    Then the door status should be UNLOCKED
    And the interior light should be ON

  # ── Test Case 3 ───────────────────────────────────────────────
  Scenario: Door unlock rejected when vehicle is moving
    Given the BCM ECU is powered on
    And the vehicle is stationary with speed 0 kmh
    And the door is currently LOCKED
    Given the vehicle speed is 40 kmh
    When the door unlock button is pressed
    Then the door status should remain LOCKED
    And the interior light should be OFF

  # ── Test Case 4 ───────────────────────────────────────────────
  Scenario: Wiper activates when ignition is ON
    Given the ignition is ON
    When the wiper switch is turned ON
    Then the wiper should be ON

  # ── Test Case 5 ───────────────────────────────────────────────
  Scenario: Wiper does not activate when ignition is OFF
    Given the ignition is OFF
    When the wiper switch is turned ON
    Then the wiper should be OFF

  # ── Test Case 6 ───────────────────────────────────────────────
  Scenario: VTG sunroof toggles to OPAQUE
    Given the VTG sunroof is currently CLEAR
    When the VTG switch is pressed
    Then the VTG status should be OPAQUE

  # ── Test Case 7 ───────────────────────────────────────────────
  Scenario: CAN Frame transmitted on door lock
    When the door lock button is pressed
    Then a CAN frame with ID 0x3A1 should be on the bus