from src.game import GameEngine, Player

def main():
    """
    Main function to run the terminal-based poker game.
    """
    # Game setup
    small_blind = 5
    big_blind = 10
    starting_chips = 1000
    num_ai_players = 4

    # Create players
    human_player = Player("Human", starting_chips, is_human=True)
    players = [human_player]
    for i in range(num_ai_players):
        players.append(Player(f"AI Bot {i+1}", starting_chips))

    # Initialize and run the game engine
    game_engine = GameEngine(players, small_blind_amount=small_blind, big_blind_amount=big_blind)

    round_number = 0
    while True:
        round_number += 1
        print(f"\n======== Starting Round {round_number} ========")
        game_engine.start_new_round()
        
        # Display human player's hand at the start of the round
        print(f"Your hand: {human_player.hand}")

        round_status = "betting_round"
        while round_status == "betting_round":
            game_engine.play_betting_round()
            round_status = game_engine.progress_to_next_round()

        # Check for game over condition (e.g., only one player has chips left)
        players_with_chips = [p for p in players if p.chips > 0]
        if len(players_with_chips) <= 1:
            winner = players_with_chips[0] if players_with_chips else None
            print(f"\n======== Game Over! ========")
            if winner:
                print(f"{winner.name} is the last player remaining and wins the game!")
            else:
                print("All players are out of chips.")
            break

        # Ask to continue to the next round
        try:
            continue_game = input("Press Enter to continue to the next round, or 'q' to quit: ")
            if continue_game.lower() == 'q':
                break
        except EOFError: # For non-interactive environments
            break


if __name__ == "__main__":
    main()
