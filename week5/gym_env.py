
import gymnasium as gym
from gymnasium import spaces
import numpy as np
from capture import capture_territory
import pygame
class RL_Arena_Env(gym.Env):
    """
    Reinforcement Learning Environment for Paper.io
    """

    def __init__(self, grid_size=15):
        self.action_to_direction = {
            0: (-1, 0),   # Up
            1: (1, 0),    # Down
            2: (0, -1),   # Left
            3: (0, 1),    # Right
        }
        super().__init__()

        self.grid_size = grid_size

        # Action Space
        # 0 = Up
        # 1 = Down
        # 2 = Left
        # 3 = Right
        self.action_space = spaces.Discrete(4)

        # Observation Space
        # Channel 0 -> Player Territory
        # Channel 1 -> Enemy Territory
        # Channel 2 -> Enemy Trail + Player Head
        self.observation_space = spaces.Box(
            low=0,
            high=1,
            shape=(grid_size, grid_size, 3),
            dtype=np.float32,
        )

        self.grid = np.zeros((grid_size, grid_size), dtype=np.int32)

        self.agent_pos = [1, 1]
        self.enemy_alive = True

        self.max_steps = 300
        self.current_step = 0
        self.cell_size = 40

        self.window = None
        self.clock = None

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)

        self.current_step = 0
        self.enemy_alive = True

    # Empty grid
        self.grid = np.zeros((self.grid_size, self.grid_size), dtype=np.int32)

    # -------------------------
    # Player setup
    # -------------------------
        self.agent_pos = [1, 1]
        self.agent_trail = []
        self.outside = False
        self.player_territory = [
        (1, 1),
        (1, 2),
        (2, 1)
        ]

        for r, c in self.player_territory:
            self.grid[r][c] = 1

    # -------------------------
    # Enemy setup (randomized)
    # -------------------------

        # Random enemy position
            # -------------------------
        # Enemy setup (randomized)
        # -------------------------

        while True:
            enemy_row = self.np_random.integers(3, self.grid_size - 5)
            enemy_col = self.np_random.integers(3, self.grid_size - 5)

            # Keep enemy away from the player's starting area
            if abs(enemy_row - 1) > 4 or abs(enemy_col - 1) > 4:
                break

        self.enemy_territory = []

        for i in range(3):
            for j in range(3):
                r = enemy_row + i
                c = enemy_col + j

                self.enemy_territory.append((r, c))
                self.grid[r][c] = 2

        # Enemy trail
        self.enemy_trail = []

# 0 = Up, 1 = Down, 2 = Left, 3 = Right
        direction = self.np_random.integers(0, 4)

        if direction == 0:  # Up

            trail_row = enemy_row - 1

            for i in range(5):
                c = enemy_col + i

                if 0 <= c < self.grid_size:
                    self.enemy_trail.append((trail_row, c))
                    self.grid[trail_row][c] = -2

        elif direction == 1:  # Down

            trail_row = enemy_row + 3

            for i in range(5):
                c = enemy_col + i

                if 0 <= c < self.grid_size and trail_row < self.grid_size:
                    self.enemy_trail.append((trail_row, c))
                    self.grid[trail_row][c] = -2

        elif direction == 2:  # Left

            trail_col = enemy_col - 1

            for i in range(5):
                r = enemy_row + i

                if 0 <= r < self.grid_size and trail_col >= 0:
                    self.enemy_trail.append((r, trail_col))
                    self.grid[r][trail_col] = -2

        else:  # Right

            trail_col = enemy_col + 3

            for i in range(5):
                r = enemy_row + i

                if 0 <= r < self.grid_size and trail_col < self.grid_size:
                    self.enemy_trail.append((r, trail_col))
                    self.grid[r][trail_col] = -2
        return self._get_obs(), {}

    def _get_obs(self):
        """
        Convert the internal grid into a 3-channel observation.

        Channel 0 -> Player territory
        Channel 1 -> Enemy territory
        Channel 2 -> Enemy trail + Player head
        """

        obs = np.zeros((self.grid_size, self.grid_size, 3),dtype=np.float32)

    # Player territory
        obs[:, :, 0] = (self.grid == 1).astype(np.float32)

    # Enemy territory
        obs[:, :, 1] = (self.grid == 2).astype(np.float32)

    # Enemy trail
        obs[:, :, 2] = (self.grid == -2).astype(np.float32)

    # Mark the player's head
        r, c = self.agent_pos
        obs[r, c, 2] = 0.5

        return obs

    def step(self, action):
        action = int(np.asarray(action).item())
        self.current_step += 1

        reward = 0
        reward += 0.01
        terminated = False
        truncated = False

    # ------------------------
    # Move the agent
    # ------------------------

        dr, dc = self.action_to_direction[action]

        new_r = self.agent_pos[0] + dr
        new_c = self.agent_pos[1] + dc

    # ------------------------
    # Wall collision
    # ------------------------

        if (
            new_r < 0
            or new_r >= self.grid_size
            or new_c < 0
            or new_c >= self.grid_size
        ):
            reward = -100
            terminated = True

            return self._get_obs(), reward, terminated, truncated, {}

        cell = self.grid[new_r, new_c]

        # Enemy territory blocks movement
        if cell == 2:
            reward -= 1
            return self._get_obs(), reward, terminated, truncated, {}

    # ------------------------
    # Hit own trail
    # ------------------------

        if cell == -1:
            reward = -100
            terminated = True

            return self._get_obs(), reward, terminated, truncated, {}

    # ------------------------
    # Hit enemy trail
    # ------------------------

        if cell == -2:

            reward = 100
            self.enemy_alive = False
            self.grid[self.grid == 2] = 0
            self.grid[self.grid == -2] = 0
            terminated = True

            self.agent_pos = [new_r, new_c]

            return self._get_obs(), reward, terminated, truncated, {}

    # ------------------------
    # Move player
    # ------------------------

        self.agent_pos = [new_r, new_c]
            # ------------------------
    # Trail / Territory Logic
    # ------------------------

        old_r, old_c = new_r - dr, new_c - dc

        if cell == 0:

            self.outside = True

            self.grid[old_r, old_c] = -1

            if (old_r, old_c) not in self.agent_trail:
                self.agent_trail.append((old_r, old_c))

            reward -= 0.05

        elif cell == 1 and self.outside:

            # Turn the trail into territory
            old_area = np.sum(self.grid == 1)
            for r, c in self.agent_trail:
                self.grid[r, c] = 1

         

            capture_territory(self.grid, 1)
            self.player_territory = list(zip(*np.where(self.grid == 1)))

            new_area = np.sum(self.grid == 1)

            reward += 2 * (new_area - old_area)

            self.agent_trail.clear()

            self.outside = False

                # ------------------------
    # Time limit
    # ------------------------

        if self.current_step >= self.max_steps:

            truncated = True

            player_tiles = np.sum(self.grid == 1)
            enemy_tiles = np.sum(self.grid == 2)

            if player_tiles > enemy_tiles:
                reward += 50
            else:
                reward -= 50

        return self._get_obs(), reward, terminated, truncated, {}

    def render(self):

        if self.window is None:
            pygame.init()

            self.window = pygame.display.set_mode(
                (
                    self.grid_size * self.cell_size,
                    self.grid_size * self.cell_size,
                )
            )

            pygame.display.set_caption("RL Arena")

            self.clock = pygame.time.Clock()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                raise SystemExit
            
        self.window.fill((255, 255, 255))

        for r in range(self.grid_size):
            for c in range(self.grid_size):

                value = self.grid[r, c]

                color = (240, 240, 240)

                if value == 1:
                    color = (50, 150, 255)      # Player territory

                elif value == -1:
                    color = (0, 0, 255)         # Player trail

                elif value == 2:
                    color = (255, 100, 100)     # Enemy territory

                elif value == -2:
                    color = (255, 0, 0)         # Enemy trail

                pygame.draw.rect(
                    self.window,
                    color,
                    (
                        c * self.cell_size,
                        r * self.cell_size,
                        self.cell_size,
                        self.cell_size,
                    ),
                )

                pygame.draw.rect(
                    self.window,
                    (200, 200, 200),
                    (
                        c * self.cell_size,
                        r * self.cell_size,
                        self.cell_size,
                        self.cell_size,
                    ),
                    1,
                )

    # Draw the player
        pygame.draw.circle(
            self.window,
            (0, 255, 0),
            (
                self.agent_pos[1] * self.cell_size + self.cell_size // 2,
                self.agent_pos[0] * self.cell_size + self.cell_size // 2,
            ),
            self.cell_size // 3,
        )

        pygame.display.flip()

        self.clock.tick(10)

    def close(self):
        if self.window is not None:
            pygame.quit()
            self.window = None