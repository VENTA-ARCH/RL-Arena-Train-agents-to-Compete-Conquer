from stable_baselines3 import PPO
from gym_env import RL_Arena_Env
import pygame

env = RL_Arena_Env(grid_size=15)

model = PPO.load("paper_io_agent")

obs, _ = env.reset()

done = False
env.render()
while True:

    

    action, _ = model.predict(obs, deterministic=True)

    obs, reward, terminated, truncated, info = env.step(action)

    env.render()

    if terminated or truncated:
        obs, _ = env.reset()

env.close()