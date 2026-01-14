import flwr as fl
from flwr.common import Context


# Config de treino (enviada para os clientes a cada rodada)
def fit_config(server_round: int):
    return {
        "lr": 0.01,
        "local_epochs": 1,
    }


def evaluate_metrics_aggregation_fn(metrics):
    # metrics: List[Tuple[num_examples, Dict[str, Scalar]]]
    total_examples = sum(n for n, _ in metrics)
    agg = {}
    for n, m in metrics:
        for k, v in m.items():
            agg[k] = agg.get(k, 0.0) + (n / total_examples) * float(v)
    return agg


if __name__ == "__main__":

    NUM_CLIENTS = 5
    NUM_ROUNDS = 20
    strategy = fl.server.strategy.FedAvg(
        fraction_fit=1.0,
        fraction_evaluate=1.0,
        min_fit_clients=NUM_CLIENTS,
        min_evaluate_clients=NUM_CLIENTS,
        min_available_clients=NUM_CLIENTS,
        on_fit_config_fn=fit_config,
        evaluate_metrics_aggregation_fn=evaluate_metrics_aggregation_fn,
    )

    # Start the server on localhost port 8080
    history = fl.server.start_server(
        server_address="0.0.0.0:8080",
        config=fl.server.ServerConfig(
            num_rounds=NUM_ROUNDS
        ),  # Example: run for 3 rounds
        strategy=strategy,
    )
    print("Loss (distributed):", history.losses_distributed)
    print("Metrics (distributed):", history.metrics_distributed)
    print("Accuracy (distributed):", history.metrics_distributed.get("accuracy", []))

    import matplotlib.pyplot as plt

    # Extrai o histórico correto
    acc_hist = history.metrics_distributed.get("accuracy", [])

    if len(acc_hist) == 0:
        print("Nenhuma métrica de acurácia encontrada.")
    else:
        rounds = [r for r, _ in acc_hist]
        accs = [a for _, a in acc_hist]

        plt.figure()
        plt.plot(rounds, accs, marker="o")
        plt.xlabel("Round")
        plt.ylabel("Accuracy (test)")
        plt.title(f"Federated MNIST (Flower Simulation) - {NUM_ROUNDS} Rounds")
        plt.grid(True)
        plt.savefig(f"federated_mnist_accuracy_rounds_{NUM_ROUNDS}.png")
