# Importing pygame
import pygame

# Imports randint and the Map class
from random import randint
from rooms import Rooms
from map import Map


class Enemy(pygame.sprite.Sprite):

    def __init__(self):
        self.TILE_SIZE: int = 32

        # Enemy movement
        self.ENEMY_MOVE_SPEED: int = 40
        self.ENEMY_BACK_AWAY_DISTANCE = 300
        self.ENEMY_TARGET_SNAP_DISTANCE = 10
        self.ENEMY_CHANGE_TARGET_CHANCE = 50

        # Enemy chances
        self.ENEMY_START_MOVING_CHANCE = 3
        self.ENEMY_SHOOT_CHANCE = 5
        self.ENEMY_SHOOT_CHANCE_DEAMPLIFIER = 1

        # Damage enemies vars
        self.START_HEALTH: int = 100
        self.BULLET_DAMAGE:int = 35
        self.ENEMY_BULLET_SIZE = 32
        self.BULLET_MOVE_SPEED: int = 60

        self.ENEMY_BULLET_DAMAGE: int = 25

        self.enemy_dict = {}

    def spawn(self, rooms_dict, room_pos, enemy_bullets):
        
        enemy_count_range = 5, 8

        room_coordinates = Map().main(rooms_dict, room_pos)[0][0]

        spawn_locations = []

        # Checks every tile
        for row_num, row in enumerate(room_coordinates):
            for collum_num, cell in enumerate(row):
                # If cell is a enemy spawn point
                if cell == "S":
                    spawn_locations.append((row_num * self.TILE_SIZE, collum_num * self.TILE_SIZE))


        # How many enemies will spawn in this room
        enemies_to_spawn_count = randint(enemy_count_range[0], enemy_count_range[1])

        for i in range(enemies_to_spawn_count):

            # Selects random spawn location
            temporary_spawn_location = spawn_locations[randint(0, len(spawn_locations) - 1)]

            # Two enemies can't have same spawn spot
            spawn_locations.remove(temporary_spawn_location)
            self.enemy_dict.update({i: (pygame.rect.Rect((temporary_spawn_location[1], temporary_spawn_location[0], 54, 55)), "moving", self.START_HEALTH)})

            try:
                enemy_bullets.pop(i)
            except:
                pass
            enemy_bullets.insert(i, (pygame.rect.Rect(temporary_spawn_location[1], temporary_spawn_location[0], self.ENEMY_BULLET_SIZE, self.ENEMY_BULLET_SIZE), pygame.Vector2(0, 0)))

        return self.enemy_dict, enemy_bullets


    def shoot(self, enemy_bullets, id, enemy, enemy_direction_to_player):

        bullet = enemy_bullets[id][0]

        bullet.x, bullet.y = enemy.x, enemy.y

        enemy_bullets.pop(id)
        enemy_bullets.insert(id, (bullet, enemy_direction_to_player))

        return enemy_bullets


    def back_away(self, clone_hitbox, repulsive_object, enemy_direction_to_repulsive_object):
        enemy_distancing_from_player_multiplier = 15

        direction = pygame.Vector2(pygame.Vector2(clone_hitbox.x, clone_hitbox.y) - pygame.Vector2(repulsive_object.x, repulsive_object.y))
        target = pygame.Vector2(randint(5, 15) * enemy_direction_to_repulsive_object.x * enemy_distancing_from_player_multiplier + clone_hitbox.x, randint(5, 15) * enemy_direction_to_repulsive_object.y * enemy_distancing_from_player_multiplier + clone_hitbox.y)
    
        return direction, target
    

    def enemy_move(self, clone_hitbox, clone_state, id, rooms_dict, room_coordinates, enemy_dict, enemies_previous_pos_dict, enemy_to_update, target_dict, player_hitbox, delta):

        if target_dict.get(id) == None:
            target_dict.update({id: pygame.Vector2(randint(10, 1400), randint(10, 800))})

        target: pygame.Vector2 = target_dict.get(id)

        enemy_is_enemy = False
        direction = target - pygame.Vector2(clone_hitbox.x, clone_hitbox.y)

        # Snaps to target if close enough
        if abs(clone_hitbox.x - target.x) < self.ENEMY_TARGET_SNAP_DISTANCE and abs(clone_hitbox.y - target.y) < self.ENEMY_TARGET_SNAP_DISTANCE:
            clone_hitbox.x, clone_hitbox.y = target
            direction = pygame.Vector2(0, 0)
            clone_state = "idle"

        # Normalizes direction and gets previous direction
        direction = direction.normalize() if direction != pygame.Vector2(0, 0) else direction
        previous_pos = enemies_previous_pos_dict.get(id) if enemies_previous_pos_dict.get(id) != None else pygame.Vector2(0, 0)

        # Does clone collide with wall?
        wall_colide = Rooms().collision(clone_hitbox, rooms_dict, room_coordinates, enemy_dict, enemy_is_enemy)
        
        # Move enemy, if enemy if now colliding with wall, cancel
        clone_hitbox.x += direction.x * self.ENEMY_MOVE_SPEED * delta
        wall_colide = Rooms().collision(clone_hitbox, rooms_dict, room_coordinates, enemy_dict, enemy_is_enemy)

        if wall_colide == "Wall" or wall_colide == "Entrance":
            clone_hitbox.x = previous_pos.x
        else:
            previous_pos.x = clone_hitbox.x


        # Same thing, but for the y axis
        clone_hitbox.y += direction.y * self.ENEMY_MOVE_SPEED * delta
        wall_colide = Rooms().collision(clone_hitbox, rooms_dict, room_coordinates, enemy_dict, enemy_is_enemy)

        if wall_colide == "Wall" or wall_colide == "Entrance":
           clone_hitbox.y = previous_pos.y
        else:
            previous_pos.y = clone_hitbox.y

        # Cycles through enemies one at a time each frame. If its id matches, update the previous pos of the enemy
        if enemy_to_update == id:
            enemies_previous_pos_dict.update({id: previous_pos})
        
        # Fixes enemies getting stuck on walls
        if randint(0, self.ENEMY_CHANGE_TARGET_CHANCE) == 1:
            target = pygame.Vector2(randint(10, 1400), randint(10, 800))

        # Back away from player
        enemy_distance_from_player = pygame.Vector2(abs(clone_hitbox.x - player_hitbox.x), abs(clone_hitbox.y - player_hitbox.y))
        enemy_direction_to_player = pygame.Vector2(clone_hitbox.x - player_hitbox.x, clone_hitbox.y - player_hitbox.y).normalize()

        if enemy_distance_from_player.x < self.ENEMY_BACK_AWAY_DISTANCE and enemy_distance_from_player.y < self.ENEMY_BACK_AWAY_DISTANCE:
            direction, target = self.back_away(clone_hitbox, player_hitbox, enemy_direction_to_player)
        
        target_dict.update({id: target})

        return target_dict, clone_hitbox, clone_state

    def for_this_clone(self, enemy_dict, screen, id, bullet_dict, bullets_spawned, enemies_to_kill: list[int], rooms_dict, room_coordinates, enemies_previous_pos_dict, enemy_to_update, player_hitbox, target_dict, enemy_bullets, player_health, delta):

        # Defines current clone
        clone_hitbox, clone_state, clone_health = enemy_dict.get(id)

        # Only execute if enemy is still alive
        if clone_hitbox == None:
            return bullets_spawned, enemies_to_kill

        # Enemy got hit
        for bullet_id in range(-4, 5):

            bullet = bullet_dict.get(bullet_id)
            bullet_spawned = bullets_spawned[bullet_id]

            # If collides with bullet, die
            if pygame.Rect.colliderect(bullet, clone_hitbox) and bullet_spawned:
                bullets_spawned.pop(bullet_id)
                bullets_spawned.insert(bullet_id, False)

                # Damage enemy
                if clone_health > 0:
                    clone_health -= self.BULLET_DAMAGE

                if clone_health <= 0:
                    if id not in enemies_to_kill:
                        enemies_to_kill.append(id)
        
        # Player got hit
        clone_bullet, bullet_move_direction = enemy_bullets[id]
        if pygame.Rect.colliderect(clone_bullet, player_hitbox):

            clone_bullet.x, clone_bullet.y = clone_hitbox.x, clone_hitbox.y
            enemy_bullets.pop(id)
            enemy_bullets.insert(id, (clone_bullet, pygame.Vector2(0, 0)))

            player_health -= self.ENEMY_BULLET_DAMAGE

            # Flash frame
            pygame.draw.rect(screen, (255, 0, 0), player_hitbox)

        if clone_state == "idle":

            # Start moving base on random chance
            clone_state = "moving" if randint(0, self.ENEMY_START_MOVING_CHANCE) == 0 else "idle"

            enemy_distance_from_player = pygame.Vector2(abs(clone_hitbox.x - player_hitbox.x), abs(clone_hitbox.y - player_hitbox.y))
            enemy_direction_to_player = pygame.Vector2(clone_hitbox.x - player_hitbox.x, clone_hitbox.y - player_hitbox.y).normalize()
            
            # If player withing enemy back away distance, back away
            if enemy_distance_from_player.x < self.ENEMY_BACK_AWAY_DISTANCE and enemy_distance_from_player.y < self.ENEMY_BACK_AWAY_DISTANCE:
                target = self.back_away(clone_hitbox, player_hitbox, enemy_direction_to_player)
                target = target[1]
                target_dict.update({id: target})

            self.ENEMY_SHOOT_CHANCE = len(enemy_dict) + self.ENEMY_SHOOT_CHANCE_DEAMPLIFIER

            if randint(0, self.ENEMY_SHOOT_CHANCE) == 0 and bullet_move_direction == pygame.Vector2(0, 0):
                enemy_bullets = self.shoot(enemy_bullets, id, clone_hitbox, enemy_direction_to_player)
        
        if bullet_move_direction != pygame.Vector2(0, 0):
            clone_bullet.x -= bullet_move_direction.x * self.BULLET_MOVE_SPEED * delta
            clone_bullet.y -= bullet_move_direction.y * self.BULLET_MOVE_SPEED * delta

            enemy_is_enemy = False
            collision_state = Rooms().collision(clone_bullet, rooms_dict, room_coordinates, enemy_dict, enemy_is_enemy)

            pygame.draw.rect(screen, (255, 255, 255), clone_bullet)

            if collision_state == "Wall" or collision_state == "Entrance":
                clone_bullet.x, clone_bullet.y = clone_hitbox.x, clone_hitbox.y
                enemy_bullets.pop(id)
                enemy_bullets.insert(id, (clone_bullet, pygame.Vector2(0, 0)))

                  
        # Not only for moving in general
        if clone_state == "moving":
            target_dict, clone_hitbox, clone_state = self.enemy_move(clone_hitbox, clone_state, id, rooms_dict, room_coordinates, enemy_dict, enemies_previous_pos_dict, enemy_to_update, target_dict, player_hitbox, delta)

        # Clone updating & rendering
        enemy_dict.update({id: (clone_hitbox, clone_state, clone_health)})
        
        # Change color base on health
        health_color_shift = 0 if clone_health == 100 else 255
        pygame.draw.rect(screen, (0 + health_color_shift, 255, 0, 255), clone_hitbox)

        return bullets_spawned, enemies_to_kill, target_dict, player_health


    def correct_dict_order(self, enemy_dict, pos_popped, enemies_previous_pos_dict):

        swap_occured = False

        enemy = None

        # For every enemy
        for enemy_id in range(len(enemy_dict)):
            enemy = enemy_dict.get(enemy_id)

            if enemy != None:

                enemy = enemy[0]

                # Gets enemy key from value
                enemy_key = [enemy_key for enemy_key, val in enemy_dict.items() if val[0] == enemy][0]

                # If key is further in list than an enemy that just died, bring its key's value down
                if enemy_key > pos_popped:
                    swap_occured = True
                    enemy_dict[enemy_key - 1] = enemy_dict.pop(enemy_key)
                    enemies_previous_pos_dict[enemy_key - 1] = enemies_previous_pos_dict.pop(enemy_key)
        
        # Prevents a bug where there's an enemy in the list, but cannot be seen or interacted with in game
        if len(enemy_dict) > 0:
            enemy_key = max(enemy_dict)

            if enemy != None and swap_occured:
                enemy_dict[enemy_key - 1] = enemy_dict.pop(enemy_key)
                enemies_previous_pos_dict[enemy_key - 1] = enemies_previous_pos_dict.pop(enemy_key)

            else:
                enemy_dict[len(enemy_dict)] = enemy_dict.pop(enemy_key)



    def run(self, screen, enemy_dict, bullet_dict, bullets_spawned, room_coordinates, rooms_dict, enemies_previous_pos_dict, enemy_to_update, player_hitbox, target_dict, enemy_bullets, player_health, delta):

        # Enemy related vars
        enemy_id_count = 0
        enemy_id_count = len(enemy_dict)
        enemies_to_kill = []
        enemy_to_update += 1

        if enemy_to_update > len(enemy_dict):
            enemy_to_update = 0

        # For every enemy
        for id in range(enemy_id_count):
            bullets_spawned, enemies_to_kill, target_dict, player_health = Enemy().for_this_clone(enemy_dict, screen, id, bullet_dict, bullets_spawned, enemies_to_kill, rooms_dict, room_coordinates, enemies_previous_pos_dict, enemy_to_update, player_hitbox, target_dict, enemy_bullets, player_health, delta)

        # Makes sure that if there was nothing popped, it doesn't swap anything 
        pos_popped = 127

        # Kills enemies
        for enemy in enemies_to_kill:
            pos_popped = enemy
            enemy_dict.pop(enemy)

        # Corrects the dict order
        Enemy().correct_dict_order(enemy_dict, pos_popped, enemies_previous_pos_dict)

        return bullets_spawned, enemy_dict, enemy_to_update, target_dict, enemy_bullets, player_health
