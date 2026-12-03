# Project nut-quads: A Poker AI

This document outlines the development of a poker AI, from the initial game engine to the strategy for machine learning integration.

## Project Goal

The primary goal of this project is to create a sophisticated AI that can play Texas Hold'em poker at a high level. This involves not only building a functional game environment but also exploring and implementing machine learning techniques to enable the AI to make intelligent, strategic decisions.

## Work Completed (As of 2025-12-04)

1.  **Core Game Engine (`src/`):**
    *   A complete game engine for Texas Hold'em was built from scratch.
    *   Core classes for `Card`, `Deck`, `Hand`, `Player`, and `GameState` were defined and implemented.
    *   The engine correctly manages game flow, including rotating blinds, dealing cards, and progressing through betting rounds (Pre-Flop, Flop, Turn, River).

2.  **Accurate Hand Evaluation (`src/hand_evaluator.py`):**
    *   A robust `HandEvaluator` was created to determine the best 5-card hand from a player's 2 hole cards and the 5 community cards.
    *   This logic correctly identifies all standard poker hands, from High Card to Royal Flush, and handles tie-breakers (kickers).
    *   The evaluator is fully integrated into the `GameEngine` for accurate showdowns.

3.  **Playable Terminal Game (`src/main.py`):**
    *   A terminal-based interface was developed, allowing a human to play against multiple AI bots.
    *   The game loop handles user input for actions (check, bet, raise, fold) and manages the progression of rounds.
    *   The AI bots currently use a simple, rule-based logic for their actions.

4.  **UI/UX Enhancements:**
    *   The terminal output has been significantly improved for clarity and aesthetics.
    *   Card representations now use Unicode emojis (e.g., A♠️, K♥️).
    *   Game rounds and player actions are clearly separated and formatted, creating a more engaging user experience.

## AI Integration Strategy

There are two primary paths we can take to integrate machine learning.

### Path 1: Supervised Learning (Recommended Next Step)

This approach involves training a model on existing data to predict opponent behavior.

*   **Goal:** Predict an opponent's next action (fold, call, bet, raise).
*   **Data Required:** A large dataset of real-world poker hand histories.
*   **High-Level Steps:**
    1.  **Data Acquisition:** Find and download a publicly available dataset of Texas Hold'em hand histories.
    2.  **Parser Implementation:** Write a script to parse the raw text files from the dataset into a structured format (e.g., CSV or a database) that captures game states, actions, and outcomes.
    3.  **Feature Engineering (`src/feature_extractor.py`):** Convert the structured game data into numerical feature vectors that the model can understand. Features would include cards, pot size, player position, betting history, etc.
    4.  **Model Training:** Train a classification model (e.g., using TensorFlow, PyTorch, or Scikit-learn) to predict a player's action based on the feature vector.
    5.  **Integration:** Load the trained model into the `GameEngine` and use it to drive the decisions of the AI bots.

### Path 2: Reinforcement Learning (Advanced Goal)

This is the state-of-the-art approach used by bots like Libratus and Pluribus. It involves training an agent to discover an optimal strategy by playing against itself.

*   **Goal:** Discover a "Game Theory Optimal" (GTO), unexploitable strategy.
*   **Method:** Implement an algorithm like **Counterfactual Regret Minimization (CFR)**.
*   **High-Level Steps:**
    1.  **Engine Optimization:** The game engine would need to be optimized for performance to handle millions of self-play simulations per second.
    2.  **CFR Algorithm:** Implement the core CFR logic, which involves tracking and minimizing "regret" for every possible decision in the game tree.
    3.  **Game Abstraction:** To make the problem solvable, we would need to simplify the game by grouping similar hands and bet sizes (e.g., "bet half pot" instead of thousands of specific bet amounts).
    4.  **Training:** Run the computationally intensive training process, likely on a powerful server for an extended period, to allow the strategy to converge towards a Nash Equilibrium.
    5.  **Integration:** The final, trained policy would be integrated into the AI bots.
