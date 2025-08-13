# Lin Xinsheng S10273812J
# PRG 1 Assignment Sundrop Caves
# Date: 10/8/2025

from random import randint

player = {} #holds all players data including name and position
game_map = [] 
fog = []
original_map = [] # save the original map layout
current_prices = {} # save the daily prices

# --- GAME SETTINGS ---

# Game Rules
TURNS_PER_DAY = 20
WIN_GP = 500

# File Names
SAVE_FILE_PREFIX = 'savegame_'
MAP_FILE_NAME = 'level1.txt'
HIGH_SCORES_FILE_NAME = 'highscores.txt'
NUM_SAVE_SLOTS = 5
NUM_HIGH_SCORES = 5

# Item Stats
TORCH_PRICE = 50
TORCH_VIEW_RADIUS = 2
DEFAULT_VIEW_RADIUS = 1
BACKPACK_UPGRADE_COST_MULTIPLIER = 2
BACKPACK_CAPACITY_INCREASE = 2

# Ore Respawn Rules
REPLENISH_CHANCE = 20

# Mineral Info
MINERAL_NAMES = {'C': 'copper', 'S': 'silver', 'G': 'gold'}
PICKAXE_PRICE = {2: 50, 3: 150}
PICKAXE_MINERALS = {
    1: ['C'],
    2: ['C', 'S'],
    3: ['C', 'S', 'G']
}
PRICES = {
    'copper': (1, 3),
    'silver': (5, 8),
    'gold': (10, 18)
}
MINING_YIELD = {
    'C': (1, 5),
    'S': (1, 3),
    'G': (1, 2)
}

# map size
MAP_WIDTH = 0
MAP_HEIGHT = 0


# --- GAME FUNCTIONS ---

# load the map from the file
def load_map(filename, map_struct):
    global MAP_WIDTH, MAP_HEIGHT
    map_struct.clear()
    lines = []
    max_width = 0
    try:
        with open(filename, 'r') as map_file:
            # find the longest row
            for line in map_file:
                stripped_line = line.rstrip()
                lines.append(stripped_line)
                if len(stripped_line) > max_width:
                    max_width = len(stripped_line)
        
        MAP_WIDTH = max_width
        MAP_HEIGHT = len(lines)

        # make the map a rectangle
        for line in lines:
            padded_line = line.ljust(max_width, ' ')
            map_struct.append(list(padded_line))

    except FileNotFoundError:
        print(f"Error: Map file '{filename}' not found. The game cannot start.")
        exit()

# clear the fog around the player
def clear_fog(fog, player):
    px = player['x']
    py = player['y']
    
    view_radius = DEFAULT_VIEW_RADIUS
    if player.get('has_torch', False):
        view_radius = TORCH_VIEW_RADIUS
    
    for y in range(max(0, py - view_radius), min(MAP_HEIGHT, py + view_radius + 1)):
        for x in range(max(0, px - view_radius), min(MAP_WIDTH, px + view_radius + 1)):
            fog[y][x] = False

# setup a new game
def initialize_game(game_map, fog, player):
    global original_map
    load_map(MAP_FILE_NAME, game_map)
    
    # save a copy of the original map
    original_map = []
    for r in range(len(game_map)):
        original_map.append(game_map[r][:])

    # cover the map with fog
    fog.clear()
    for _ in range(MAP_HEIGHT):
        fog.append([True] * MAP_WIDTH)

    # setup the player's starting stats
    player.clear()
    player['name'] = ""
    player['x'], player['y'] = 0, 0
    player['portal_x'], player['portal_y'] = 0, 0
    player['copper'], player['silver'], player['gold'] = 0, 0, 0
    player['warehouse_copper'] = 0
    player['warehouse_silver'] = 0
    player['warehouse_gold'] = 0
    player['GP'] = 0
    player['day'] = 1
    player['steps'] = 0
    player['turns'] = TURNS_PER_DAY
    player['pickaxe'] = 1
    player['backpack_capacity'] = 10
    player['has_torch'] = False

    update_daily_prices()
    clear_fog(fog, player)

# check how many items are in the backpack
def get_player_load(player):
    return player['copper'] + player['silver'] + player['gold']

# show the map
def draw_map(game_map, fog, player, in_town):
    print("\n--- Mine Map ---")
    player_map_x, player_map_y = (-1, -1) if in_town else (player['x'], player['y'])
    is_portal_set_in_mine = (player['portal_x'], player['portal_y']) != (0, 0)

    # Draw top border
    print("+" + "-" * MAP_WIDTH + "+")

    for y in range(MAP_HEIGHT):
        row_str = "|"
        for x in range(MAP_WIDTH):
            if x == player_map_x and y == player_map_y:
                row_str += "M"
            elif is_portal_set_in_mine and x == player['portal_x'] and y == player['portal_y']:
                row_str += "P"
            elif fog[y][x]:
                row_str += "?"
            else:
                row_str += game_map[y][x]
        row_str += "|"
        print(row_str)

    # Draw bottom border
    print("+" + "-" * MAP_WIDTH + "+")
    print()

# show the area around the player
def draw_view(game_map, player):
    print(f"\n--- DAY {player['day']} ---")
    px, py = player['x'], player['y']
    view_radius = TORCH_VIEW_RADIUS if player.get('has_torch', False) else DEFAULT_VIEW_RADIUS
    viewport_size = (view_radius * 2) + 1
    is_portal_set_in_mine = (player['portal_x'], player['portal_y']) != (0, 0)

    print("+" + "-" * viewport_size + "+")
    for y_offset in range(-view_radius, view_radius + 1):
        row_str = "|"
        for x_offset in range(-view_radius, view_radius + 1):
            view_x, view_y = px + x_offset, py + y_offset

            if not (0 <= view_y < MAP_HEIGHT and 0 <= view_x < MAP_WIDTH):
                row_str += "#"
            elif x_offset == 0 and y_offset == 0:
                row_str += "M"
            elif is_portal_set_in_mine and view_x == player['portal_x'] and view_y == player['portal_y']:
                row_str += "P"
            else:
                row_str += game_map[view_y][view_x]
        row_str += "|"
        print(row_str)
    print("+" + "-" * viewport_size + "+")
    print(f"Turns left: {player['turns']}   Load: {get_player_load(player)} / {player['backpack_capacity']}   Steps: {player['steps']}")

# show player's info
def show_information(player, in_mine):
    print("\n--- Player Information ---")
    print(f"Name: {player['name']}")
    if in_mine:
        print(f"Current position: ({player['x']}, {player['y']})")
    else:
        print(f"Portal position: ({player['portal_x']}, {player['portal_y']})")

    pickaxe_type = {1: 'copper', 2: 'silver', 3: 'gold'}[player['pickaxe']]
    print(f"Pickaxe level: {player['pickaxe']} ({pickaxe_type})")
    print(f"Magic Torch: {'Yes' if player.get('has_torch', False) else 'No'}")
    
    print(f"Load: {get_player_load(player)} / {player['backpack_capacity']}")
    if in_mine:
        print(f"  - Copper: {player['copper']}")
        print(f"  - Silver: {player['silver']}")
        print(f"  - Gold: {player['gold']}")
    else:
        print("\n--- Warehouse ---")
        print(f"  - Copper: {player['warehouse_copper']}")
        print(f"  - Silver: {player['warehouse_silver']}")
        print(f"  - Gold: {player['warehouse_gold']}")

    print(f"\nGP: {player['GP']}")
    print(f"Total steps taken: {player['steps']}")
    print("--------------------------\n")

# get a summary of a save file
def get_save_summary(slot):
    filename = f"{SAVE_FILE_PREFIX}{slot}.txt"
    try:
        with open(filename, 'r') as f:
            summary_data = {}
            for line in f:
                if line.strip() == '---MAP---':
                    break
                if ':' in line:
                    key, value = line.strip().split(':', 1)
                    if key in ['name', 'day', 'GP']:
                        summary_data[key] = value
            
            if all(k in summary_data for k in ['name', 'day', 'GP']):
                return f"'{summary_data['name']}' - Day: {summary_data['day']}, GP: {summary_data['GP']}"
            else:
                return "[Corrupted Data]"
    except FileNotFoundError:
        return "[Empty Slot]"
    except Exception:
        return "[Corrupted Data]"

# show the save menu
def handle_save(game_map, fog, player):
    print("\n--- Save Game ---")
    for i in range(1, NUM_SAVE_SLOTS + 1):
        print(f"({i}) {get_save_summary(i)}")
    print(f"({NUM_SAVE_SLOTS + 1}) Cancel")
    
    while True:
        try:
            choice = int(input(f"Choose a slot to save to (1-{NUM_SAVE_SLOTS}): "))
            if 1 <= choice <= NUM_SAVE_SLOTS:
                save_game(game_map, fog, player, choice)
                break
            elif choice == NUM_SAVE_SLOTS + 1:
                print("Save cancelled.")
                break
            else:
                print(f"Invalid slot. Please choose a number between 1 and {NUM_SAVE_SLOTS}.")
        except ValueError:
            print("Invalid input. Please enter a number.")

# save the game to a file
def save_game(game_map, fog, player, slot):
    filename = f"{SAVE_FILE_PREFIX}{slot}.txt"
    try:
        with open(filename, 'w') as f:
            for key, value in player.items():
                f.write(f"{key}:{value}\n")
            
            f.write("---MAP---\n")
            for row in game_map:
                f.write("".join(row) + '\n')
            
            f.write("---FOG---\n")
            for row in fog:
                f.write(",".join([str(v) for v in row]) + '\n')
            
            f.write("---ORIGINAL_MAP---\n")
            for row in original_map:
                f.write("".join(row) + '\n')

        print(f"\nGame saved to slot {slot}.")
    except IOError as e:
        print(f"\nError: Could not save the game. {e}")

# show the load menu
def handle_load(game_map, fog, player):
    print("\n--- Load Game ---")
    for i in range(1, NUM_SAVE_SLOTS + 1):
        print(f"({i}) {get_save_summary(i)}")
    print(f"({NUM_SAVE_SLOTS + 1}) Cancel")

    while True:
        try:
            choice = int(input(f"Choose a slot to load from (1-{NUM_SAVE_SLOTS}): "))
            if 1 <= choice <= NUM_SAVE_SLOTS:
                return load_game(game_map, fog, player, choice)
            elif choice == NUM_SAVE_SLOTS + 1:
                print("Load cancelled.")
                return False
            else:
                print(f"Invalid slot. Please choose a number between 1 and {NUM_SAVE_SLOTS}.")
        except ValueError:
            print("Invalid input. Please enter a number.")

# convert strings from the save file back to the right type
def convert_value(value_str):
    if value_str == 'True':
        return True
    if value_str == 'False':
        return False
    if value_str.isdigit():
        return int(value_str)
    return value_str

# load the game from a file
def load_game(game_map, fog, player, slot):
    global MAP_WIDTH, MAP_HEIGHT, original_map
    filename = f"{SAVE_FILE_PREFIX}{slot}.txt"
    try:
        with open(filename, 'r') as f:
            lines = f.readlines()
            
            player.clear()
            game_map_raw = []
            fog.clear()
            original_map_raw = []
            
            section = 'player'
            for line in lines:
                line = line.strip()
                if not line: continue
                if line == '---MAP---':
                    section = 'map'
                    continue
                elif line == '---FOG---':
                    section = 'fog'
                    continue
                elif line == '---ORIGINAL_MAP---':
                    section = 'original_map'
                    continue

                if section == 'player':
                    key, value = line.split(':', 1)
                    player[key] = convert_value(value)
                elif section == 'map':
                    game_map_raw.append(list(line))
                elif section == 'fog':
                    fog_row = [v == 'True' for v in line.split(',')]
                    fog.append(fog_row)
                elif section == 'original_map':
                    original_map_raw.append(list(line))

            max_width = 0
            for row in game_map_raw:
                if len(row) > max_width:
                    max_width = len(row)
            if not original_map_raw: # Handle old saves without original map
                original_map = []
                load_map(MAP_FILE_NAME, original_map)
                if MAP_WIDTH > max_width:
                    max_width = MAP_WIDTH
            else:
                for row in original_map_raw:
                    if len(row) > max_width:
                        max_width = len(row)
                original_map.clear()
                for row in original_map_raw:
                    padded_row = row + [' '] * (max_width - len(row))
                    original_map.append(padded_row)

            game_map.clear()
            for row in game_map_raw:
                padded_row = row + [' '] * (max_width - len(row))
                game_map.append(padded_row)
            
            MAP_HEIGHT = len(game_map)
            MAP_WIDTH = max_width if MAP_HEIGHT > 0 else 0

        update_daily_prices()
        print(f"\nGame loaded from slot {slot}.")
        return True
    except FileNotFoundError:
        print("\nThis slot is empty.")
        return False
    except Exception as e:
        print(f"\nError loading game: The save file might be corrupted. {e}")
        return False

# sort the high scores
def get_score_sort_key(score):
    return (score['days'], score['steps'], -score['gp'])

# make empty spots grow new ore
def replenish_nodes(game_map, original_map_ref, player_ref):
    replenished_count = 0
    for y in range(MAP_HEIGHT):
        for x in range(MAP_WIDTH):
            if x == player_ref['x'] and y == player_ref['y']:
                continue
            
            if game_map[y][x] == ' ':
                original_tile = original_map_ref[y][x]
                if original_tile in MINERAL_NAMES:
                    if randint(1, 100) <= REPLENISH_CHANCE:
                        replenished_count += 1
                        game_map[y][x] = original_tile
    if replenished_count > 0:
        print("\nSome ores have been replenished.")

# show the top high scores
def show_high_scores():
    scores = []
    try:
        with open(HIGH_SCORES_FILE_NAME, 'r') as f:
            for line in f:
                if not line.strip():
                    continue
                parts = line.strip().split(',')
                score_dict = {}
                for part in parts:
                    if ':' in part:
                        key, value = part.split(':', 1)
                        score_dict[key] = convert_value(value)
                if all(k in score_dict for k in ['name', 'days', 'steps', 'gp']):
                    scores.append(score_dict)
    except FileNotFoundError:
        print("\nNo high scores recorded yet. Be the first to win!")
        return
    
    if not scores:
        print("\nNo high scores recorded yet. Be the first to win!")
        return

    scores.sort(key=get_score_sort_key)
    
    print("\n--- Top 5 High Scores ---")
    print("Rank | Player Name | Days | Steps | Final GP")
    print("---------------------------------------------")
    rank = 1
    for score in scores[:NUM_HIGH_SCORES]:
        print(f"{rank:<4} | {score['name']:<11} | {score['days']:<4} | {score['steps']:<5} | {score['gp']}")
        rank += 1
    print("---------------------------------------------")

# add a new score to the high score file
def update_high_scores(player):
    scores = []
    try:
        with open(HIGH_SCORES_FILE_NAME, 'r') as f:
            for line in f:
                if not line.strip():
                    continue
                parts = line.strip().split(',')
                score_dict = {}
                for part in parts:
                    if ':' in part:
                        key, value = part.split(':', 1)
                        score_dict[key] = convert_value(value)
                if all(k in score_dict for k in ['name', 'days', 'steps', 'gp']):
                    scores.append(score_dict)
    except FileNotFoundError:
        pass

    new_score = {
        'name': player['name'],
        'days': player['day'],
        'steps': player['steps'],
        'gp': player['GP']
    }
    scores.append(new_score)
    
    scores.sort(key=get_score_sort_key)

    try:
        with open(HIGH_SCORES_FILE_NAME, 'w') as f:
            for score in scores[:NUM_HIGH_SCORES]:
                score_parts = []
                for key, value in score.items():
                    score_parts.append(f"{key}:{value}")
                f.write(",".join(score_parts) + '\n')
    except IOError as e:
        print(f"\nError updating high scores: {e}")

# show the main menu
def show_main_menu():
    print("\n--- Main Menu ---")
    print("(N)ew game")
    print("(L)oad saved game")
    print("(H)igh scores")
    print("(Q)uit")
    print("-----------------")

# show the town menu
def show_town_menu(player):
    print(f"\nDAY {player['day']}")
    print("--- Sundrop Town ---")
    print("(B)uy stuff")
    print("(S)ell from Warehouse")
    print("See Player (I)nformation")
    print("See Mine (M)ap")
    print("(E)nter mine")
    print("Sa(V)e game")
    print("(Q)uit to main menu")
    print("--------------------")

# move ores from backpack to warehouse
def deposit_ores_to_warehouse(player):
    if get_player_load(player) > 0:
        print("\nMoving ores to warehouse...")
        player['warehouse_copper'] += player['copper']
        player['warehouse_silver'] += player['silver']
        player['warehouse_gold'] += player['gold']
        player['copper'], player['silver'], player['gold'] = 0, 0, 0

# handles the shop
def shop_menu(player):
    while True:
        print("\n--- Shop Menu ---")
        
        next_pick_lvl = player['pickaxe'] + 1
        if next_pick_lvl in PICKAXE_PRICE:
            price = PICKAXE_PRICE[next_pick_lvl]
            mineral_type = {2: 'silver', 3: 'gold'}[next_pick_lvl]
            print(f"(P)ickaxe upgrade to Level {next_pick_lvl} to mine {mineral_type} ore for {price} GP")

        backpack_price = player['backpack_capacity'] * BACKPACK_UPGRADE_COST_MULTIPLIER
        new_capacity = player['backpack_capacity'] + BACKPACK_CAPACITY_INCREASE
        print(f"(B)ackpack upgrade to carry {new_capacity} items for {backpack_price} GP")
        
        if not player.get('has_torch', False):
            print(f"(T)orch to increase viewport to 5x5 for {TORCH_PRICE} GP")
        
        print("(L)eave shop")
        print("-----------------")
        print(f"GP: {player['GP']}")
        
        choice = input("Your choice? ").upper()

        if choice == 'P' and next_pick_lvl in PICKAXE_PRICE:
            price = PICKAXE_PRICE[next_pick_lvl]
            if player['GP'] >= price:
                player['GP'] -= price
                player['pickaxe'] = next_pick_lvl
                mineral_type = {2: 'silver', 3: 'gold'}[next_pick_lvl]
                print(f"\nCongratulations! You can now mine {mineral_type}!")
            else:
                print("\nNot enough GP for the pickaxe upgrade.")

        elif choice == 'B':
            price = player['backpack_capacity'] * BACKPACK_UPGRADE_COST_MULTIPLIER
            if player['GP'] >= price:
                player['GP'] -= price
                player['backpack_capacity'] += BACKPACK_CAPACITY_INCREASE
                print(f"\nCongratulations! You can now carry {player['backpack_capacity']} items!")
            else:
                print("\nNot enough GP for the backpack upgrade.")
        
        elif choice == 'T' and not player.get('has_torch', False):
            if player['GP'] >= TORCH_PRICE:
                player['GP'] -= TORCH_PRICE
                player['has_torch'] = True
                print("\nCongratulations! You bought the Magic Torch!")
            else:
                print("\nNot enough GP for the Magic Torch.")

        elif choice == 'L':
            print("\nYou leave the shop.")
            break
        else:
            print("\nInvalid choice, please try again.")

# handles the warehouse
def sell_menu(player):
    while True:
        print("\n--- Warehouse ---")
        print("Your stored ores:")
        
        c_min, c_max = PRICES['copper']
        s_min, s_max = PRICES['silver']
        g_min, g_max = PRICES['gold']

        print(f" (C)opper: {player['warehouse_copper']} (Price Range: {c_min}-{c_max}, Current: {current_prices['copper']} GP)")
        print(f" (S)ilver: {player['warehouse_silver']} (Price Range: {s_min}-{s_max}, Current: {current_prices['silver']} GP)")
        print(f" (G)old:   {player['warehouse_gold']} (Price Range: {g_min}-{g_max}, Current: {current_prices['gold']} GP)")
        print("\n (L)eave Warehouse")
        print("-----------------")
        print(f"GP: {player['GP']}")
        
        choice = input("What would you like to sell? ").upper()

        if choice in ['C', 'S', 'G']:
            mineral = {'C': 'copper', 'S': 'silver', 'G': 'gold'}[choice]
            warehouse_key = f"warehouse_{mineral}"
            
            if player[warehouse_key] == 0:
                print(f"\nYou have no {mineral} to sell.")
                continue

            while True:
                try:
                    amount_to_sell = int(input(f"How many {mineral} to sell? (You have {player[warehouse_key]}): "))
                    if 0 < amount_to_sell <= player[warehouse_key]:
                        gp_earned = amount_to_sell * current_prices[mineral]
                        player[warehouse_key] -= amount_to_sell
                        player['GP'] += gp_earned
                        print(f"\nYou sold {amount_to_sell} {mineral} for {gp_earned} GP.")
                        break
                    elif amount_to_sell == 0:
                        break
                    else:
                        print("Invalid amount.")
                except ValueError:
                    print("Please enter a valid number.")

        elif choice == 'L':
            print("\nYou leave the warehouse.")
            break
        else:
            print("\nInvalid choice.")

# set new random prices for the day
def update_daily_prices():
    global current_prices
    for mineral, (min_p, max_p) in PRICES.items():
        current_prices[mineral] = randint(min_p, max_p)

# handles player actions in the mine
def mine_menu(game_map, fog, player):
    while True:
        if player['turns'] <= 0:
            print("\nYou are exhausted.")
            print("You place your portal stone here and zap back to town...")
            player['portal_x'], player['portal_y'] = player['x'], player['y']
            return 'town'

        draw_view(game_map, player)
        print("(WASD) to move")
        print("(M)ap, (I)nformation, (P)ortal, (Q)uit to main menu")
        action = input("Action? ").upper()

        if action in ['W', 'A', 'S', 'D']:
            dx, dy = 0, 0
            if action == 'W': dy = -1
            elif action == 'S': dy = 1
            elif action == 'A': dx = -1
            elif action == 'D': dx = 1
            
            new_x, new_y = player['x'] + dx, player['y'] + dy

            if not (0 <= new_y < MAP_HEIGHT and 0 <= new_x < MAP_WIDTH):
                print("\nYou can't move past the edge of the map.")
                continue

            destination_tile = game_map[new_y][new_x]
            can_mine = destination_tile in PICKAXE_MINERALS[player['pickaxe']]
            is_mineral = destination_tile in MINERAL_NAMES

            if is_mineral and not can_mine:
                print(f"\nYour pickaxe is not good enough to mine {MINERAL_NAMES[destination_tile]}.")
                continue

            if is_mineral and get_player_load(player) >= player['backpack_capacity']:
                print("\nYou can't carry any more, so you can't go that way.")
                continue
            
            player['turns'] -= 1
            player['x'], player['y'] = new_x, new_y
            player['steps'] += 1
            clear_fog(fog, player)

            if is_mineral:
                mineral_type = MINERAL_NAMES[destination_tile]
                yield_min, yield_max = MINING_YIELD[destination_tile]
                mined_amount = randint(yield_min, yield_max)
                
                print(f"\nYou mined {mined_amount} piece(s) of {mineral_type}.")
                
                space_left = player['backpack_capacity'] - get_player_load(player)
                if mined_amount > space_left:
                    print(f"...but you can only carry {space_left} more piece(s)!")
                    mined_amount = space_left
                
                player[mineral_type] += mined_amount
                game_map[new_y][new_x] = ' ' # ore is gone

            if destination_tile == 'T':
                print("\nYou have returned to Sundrop Town.")
                player['portal_x'], player['portal_y'] = 0, 0
                return 'town'

        elif action == 'M':
            draw_map(game_map, fog, player, in_town=False)
        elif action == 'I':
            show_information(player, in_mine=True)
        elif action == 'P':
            print("\nYou place your portal stone here and zap back to town.")
            player['portal_x'], player['portal_y'] = player['x'], player['y']
            return 'town'
        elif action == 'Q':
            return 'main'
        else:
            print("\nInvalid action.")

# main game loop
def main():
    game_state = 'main'
    print("---------------- Welcome to Sundrop Caves! ----------------")
    print("You spent all your money to get the deed to a mine, a small")
    print("  backpack, a simple pickaxe and a magical portal stone.")
    print()
    print(f"How quickly can you get the {WIN_GP} GP you need to retire")
    print("  and live happily ever after?")
    print("-----------------------------------------------------------")

    while True:
        if game_state == 'main':
            show_main_menu()
            choice = input("Your choice? ").upper()
            if choice == 'N':
                initialize_game(game_map, fog, player)
                print("Greetings, miner! What is your name? ", end="")
                player['name'] = input()
                print(f"Pleased to meet you, {player['name']}. Welcome to Sundrop Town!")
                game_state = 'town'
            elif choice == 'L':
                if handle_load(game_map, fog, player):
                    game_state = 'town'
            elif choice == 'H':
                show_high_scores()
            elif choice == 'Q':
                print("\nThanks for playing!")
                break
            else:
                print("\nInvalid choice.")

        elif game_state == 'town':
            deposit_ores_to_warehouse(player)

            # check if player won
            if player['GP'] >= WIN_GP:
                print(f"\nWoo-hoo! Well done, {player['name']}, you have {player['GP']} GP!")
                print("You now have enough to retire and play video games every day.")
                print(f"And it only took you {player['day']} days and {player['steps']} steps! You win!")
                update_high_scores(player)
                game_state = 'main'
                continue

            show_town_menu(player)
            choice = input("Your choice? ").upper()
            
            if choice == 'B':
                shop_menu(player)
            elif choice == 'S':
                sell_menu(player)
            elif choice == 'I':
                show_information(player, in_mine=False)
            elif choice == 'M':
                draw_map(game_map, fog, player, in_town=True)
            elif choice == 'E':
                replenish_nodes(game_map, original_map, player)
                player['day'] += 1
                player['turns'] = TURNS_PER_DAY
                update_daily_prices()
                
                player['x'], player['y'] = player['portal_x'], player['portal_y']
                
                # use up the portal
                if (player['portal_x'], player['portal_y']) != (0, 0):
                    player['portal_x'], player['portal_y'] = 0, 0
                
                clear_fog(fog, player)
                game_state = 'mine'

            elif choice == 'V':
                handle_save(game_map, fog, player)
            elif choice == 'Q':
                game_state = 'main'
            else:
                print("\nInvalid choice.")

        elif game_state == 'mine':
            new_state = mine_menu(game_map, fog, player)
            game_state = new_state

# runs the game
if __name__ == "__main__":
    main()