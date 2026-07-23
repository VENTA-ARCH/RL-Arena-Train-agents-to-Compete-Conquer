from stable_baselines3 import PPO
from stable_baselines3.common.env_checker import check_env

from gym_env import RL_Arena_Env


def main():

    env = RL_Arena_Env(grid_size=15)

    # Verify Gym compatibility

    check_env(env)

    model = PPO(
    "MlpPolicy",
    env,
    verbose=1,
    learning_rate=0.002,
    n_steps=2048,
    batch_size=64,
    gamma=0.99,
    )

    model.learn(total_timesteps=300000)

    model.save("paper_io_agent")


if __name__ == "__main__":
    main()