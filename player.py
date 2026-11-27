# Importing pygame
import pygame
import math

# Importing from the rooms script
from rooms import Rooms


class Player:
    
    def __init__(self):
    
        # Variables
        self.PLAYER_MOVEMENT_SPEED: int = 65
        self.DODGE_ROLL_MULTIPLIER: int = 5
        self.DODGE_ROLL_DURATION: int = 3
        self.COLLISON_STEPS: int = 5


    def input_processing(self):
        
        # Key input
        key_pressed = pygame.key.get_pressed()
        player_direction: pygame.Vector2 = pygame.Vector2(0, 0)

        # Direction
        if key_pressed[pygame.K_w]:
            player_direction.y = -1
        
        if key_pressed[pygame.K_s]:
            player_direction.y = 1

        if key_pressed[pygame.K_a]:
            player_direction.x = -1

        if key_pressed[pygame.K_d]:
            player_direction.x = 1
        

        # Direction normalization
        if player_direction != pygame.Vector2(0, 0):
            player_direction = player_direction.normalize()

        return key_pressed, player_direction


    def entrance(self, player_hitbox, room) -> list:

        # Sorry for the spaghetti code, idk how else to do this, because tha match function only processes == operations, but not >/< operations
        if player_hitbox.x < 100:
            return ["x", 1400, (room[0] - 1, room[1])]
        if player_hitbox.x > 1400:
            return ["x", 100, (room[0] + 1, room[1])]

        if player_hitbox.y < 70:
            return ["y", 750, (room[0], room[1] - 1)]
        if player_hitbox.y > 750:
            return ["y", 70, (room[0], room[1] + 1)]
        

        # Dw about this
        return [None]
    
    def enemy_push(self, player_hitbox, wall_colide, delta, speed_boost_multiplier):

        # Constants
        ENEMY_SIZE = 55
        ENEMY_TO_PLAYER_PUSH_SPEED_MULTIPLIER = 0

        # String to rect conversion
        enemy_info = str(wall_colide).split("ect(")[1][:-2].split()
        enemy_info = [element[: -1] for element in enemy_info]
        enemy_info[3] = str(ENEMY_SIZE)
        
        enemy = pygame.rect.Rect(int(enemy_info[0]), int(enemy_info[1]), int(enemy_info[2]), int(enemy_info[3]))

        # Push force -steel or smth idk
        enemy_offset = pygame.Vector2(enemy.x, enemy.y) - pygame.Vector2(player_hitbox.x, player_hitbox.y)
        enemy_angle = -math.degrees(math.atan2(enemy_offset.y, enemy_offset.x))
        theta = enemy_angle * (math.pi / 180)

        player_direction = pygame.Vector2(-math.cos(theta), math.sin(theta)).normalize()

        # Applying force
        player_hitbox.x += player_direction.x * delta * speed_boost_multiplier * self.PLAYER_MOVEMENT_SPEED * ENEMY_TO_PLAYER_PUSH_SPEED_MULTIPLIER
        player_hitbox.y += player_direction.y * delta * speed_boost_multiplier * self.PLAYER_MOVEMENT_SPEED * ENEMY_TO_PLAYER_PUSH_SPEED_MULTIPLIER

    def colliding(self, player_hitbox, previous_pos, delta, player_direction, rooms_dict, room_coordinates, speed_boost_multiplier, enemy_dict):

        player_is_enemy = False

        # Checks if player is colliding with wall
        wall_colide = Rooms().collision(player_hitbox, rooms_dict, room_coordinates, enemy_dict, player_is_enemy)

        room_entered = False

        # If exiting room
        if wall_colide == "Entrance":

            room_entered = True

            entrance_vars: list = Player().entrance(player_hitbox, room_coordinates)

            room_coordinates = tuple(entrance_vars[2])

            if entrance_vars[0] == "x":
                player_hitbox.x = entrance_vars[1]
            else:
                player_hitbox.y = entrance_vars[1]

            # Bug fix
            player_is_enemy = True
        

        # Move player, if player if now colliding with wall, cancel
        player_hitbox.x += player_direction.x * self.PLAYER_MOVEMENT_SPEED * speed_boost_multiplier * delta
        wall_colide = Rooms().collision(player_hitbox, rooms_dict, room_coordinates, enemy_dict, player_is_enemy)

        if wall_colide == "Wall" or str(wall_colide)[:5] == "Enemy":

            player_hitbox.x = previous_pos.x
            step_distance = self.PLAYER_MOVEMENT_SPEED / self.COLLISON_STEPS
            for i in range(round(step_distance)):
                
                previous_pos.x = player_hitbox.x
                player_hitbox.x += player_direction.x * step_distance * delta

                wall_colide = Rooms().collision(player_hitbox, rooms_dict, room_coordinates, enemy_dict, player_is_enemy)
                
                if wall_colide:
                    player_hitbox.x = previous_pos.x
                    break

        else:
            previous_pos.x = player_hitbox.x


        # Same thing, but for the y axis
        player_hitbox.y += player_direction.y * self.PLAYER_MOVEMENT_SPEED * speed_boost_multiplier * delta
        wall_colide = Rooms().collision(player_hitbox, rooms_dict, room_coordinates, enemy_dict, player_is_enemy)

        if wall_colide == "Wall" or str(wall_colide)[:5] == "Enemy":
            
            player_hitbox.y = previous_pos.y
            step_distance = self.PLAYER_MOVEMENT_SPEED / self.COLLISON_STEPS
            for i in range(round(step_distance)):
                
                previous_pos.y = player_hitbox.y
                player_hitbox.y += player_direction.y * step_distance * delta

                wall_colide = Rooms().collision(player_hitbox, rooms_dict, room_coordinates, enemy_dict, player_is_enemy)  
                             
                if wall_colide:
                    player_hitbox.y = previous_pos.y
                    break

        else:
            previous_pos.y = player_hitbox.y

        if str(wall_colide)[:5] == "Enemy":
            Player().enemy_push(player_hitbox, wall_colide, delta, speed_boost_multiplier)

        
        return previous_pos, player_hitbox, room_coordinates, room_entered

    
    def dodge_roll(self, dodge_roll_cooldown, key_pressed) -> bool:

        # Dodge roll
        if dodge_roll_cooldown <= 0:
            if key_pressed[pygame.K_SPACE]:
                return True
        
        return False


    def speed_boost(self, boost_timer, dodge_roll_initiated) -> tuple[float, float]:

        # Deafult value
        boost_multiplier = 1

        # Starts speed boost timer
        if dodge_roll_initiated:
            boost_timer = self.DODGE_ROLL_DURATION


        # Actually applies speed boost
        if boost_timer > 0:
            boost_multiplier = self.DODGE_ROLL_MULTIPLIER

        return boost_multiplier, boost_timer


    # Runs the class functions
    def run(self, player_hitbox, dodge_roll_cooldown, previous_pos, delta, rooms_dict, room_coordinates, speed_boost_timer, screen, enemy_dict):

        key_pressed, player_direction = Player().input_processing()

        dodge_roll_initiated: bool = Player().dodge_roll(dodge_roll_cooldown, key_pressed)
        speed_boost_multiplier, speed_boost_timer = Player().speed_boost(speed_boost_timer, dodge_roll_initiated)
       
        previous_pos, player_hitbox, room_coordinates, room_entered = Player().colliding(player_hitbox, previous_pos, delta, player_direction, rooms_dict, room_coordinates, speed_boost_multiplier, enemy_dict)

        pygame.draw.rect(screen, (0, 255, 175), player_hitbox)

        return dodge_roll_initiated, previous_pos, room_coordinates, speed_boost_multiplier, speed_boost_timer, room_entered
