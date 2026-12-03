from src.game import GameEngine, Player


def flush_log(engine):
    for line in engine.drain_log():
        print(line)


def prompt_human(engine, player):
    """Asks the human for a legal action and returns (action, amount)."""
    gs = engine.game_state
    legal = engine.get_legal_actions(player)
    options = []
    for a in legal["actions"]:
        if a == "call":
            options.append(f"call ({legal['callAmount']})")
        elif a in ("bet", "raise"):
            options.append(f"{a} ({legal['minRaiseTo']}-{legal['maxRaiseTo']})")
        else:
            options.append(a)
    print(f"\nBoard: {gs.community_cards or '-'} | Pot: {gs.pot} | Your hand: {player.hand} | Chips: {player.chips}")
    while True:
        raw = input(f"Your action [{', '.join(options)}]: ").strip().lower().split()
        if not raw or raw[0] not in legal["actions"]:
            print("Invalid action.")
            continue
        action = raw[0]
        if action in ("bet", "raise"):
            try:
                amount = int(raw[1]) if len(raw) > 1 else int(input("Raise to: "))
            except ValueError:
                print("Please enter a whole number.")
                continue
            if not legal["minRaiseTo"] <= amount <= legal["maxRaiseTo"]:
                print(f"Amount must be between {legal['minRaiseTo']} and {legal['maxRaiseTo']}.")
                continue
            return action, amount
        return action, None


def main():
    """Runs the terminal-based poker game."""
    small_blind = 5
    big_blind = 10
    starting_chips = 1000
    num_ai_players = 4

    human_player = Player("Human", starting_chips, is_human=True)
    players = [human_player] + [Player(f"AI Bot {i + 1}", starting_chips) for i in range(num_ai_players)]
    engine = GameEngine(players, small_blind_amount=small_blind, big_blind_amount=big_blind)

    while True:
        print(f"\n{'=' * 50}")
        engine.start_new_round()
        flush_log(engine)
        while not engine.hand_over:
            engine.play_bots()
            flush_log(engine)
            if engine.hand_over:
                break
            action, amount = prompt_human(engine, human_player)
            engine.apply_action(human_player, action, amount)
            flush_log(engine)

        print(f"\nCommunity cards: {engine.game_state.community_cards}")
        for p in players:
            if not p.folded and engine.result["showdown"]:
                print(f"  {p.name}: {p.hand}")
        print("Chips: " + ", ".join(f"{p.name} {p.chips}" for p in players))

        if engine.is_game_over():
            print(f"\n{'=' * 50}\nGAME OVER\n{'=' * 50}")
            break
        try:
            if input("Press Enter for the next hand, or 'q' to quit: ").strip().lower() == "q":
                break
        except EOFError:
            break


if __name__ == "__main__":
    main()
