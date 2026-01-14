import random
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import DataLoader, Subset
import torchvision
import torchvision.transforms as transforms

import flwr as fl
from flwr.common import Context

SEED = 42
random.seed(SEED)
np.random.seed(SEED)
torch.manual_seed(SEED)

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

transform = transforms.Compose(
    [
        transforms.ToTensor(),
        transforms.Normalize((0.1307,), (0.3081,)),
    ]
)

trainset = torchvision.datasets.MNIST(
    root="./data", train=True, download=True, transform=transform
)
testset = torchvision.datasets.MNIST(
    root="./data", train=False, download=True, transform=transform
)


def partition_dataset_iid(dataset, num_clients: int):
    """Particiona IID: divide índices em blocos iguais por cliente."""
    n = len(dataset)
    indices = np.random.permutation(n)
    splits = np.array_split(indices, num_clients)
    return [split.tolist() for split in splits]


NUM_CLIENTS = 5
client_partitions = partition_dataset_iid(trainset, NUM_CLIENTS)

BATCH_SIZE = 32


def get_client_loaders(cid: int):
    if not (0 <= cid < NUM_CLIENTS):
        raise ValueError(f"cid inválido: {cid} (esperado 0..{NUM_CLIENTS-1})")

    train_idx = client_partitions[cid]
    trainloader = DataLoader(
        Subset(trainset, train_idx), batch_size=BATCH_SIZE, shuffle=True
    )
    testloader = DataLoader(testset, batch_size=256, shuffle=False)
    return trainloader, testloader


class SimpleCNN(nn.Module):
    def __init__(self):
        super().__init__()
        self.conv1 = nn.Conv2d(1, 16, 3, padding=1)
        self.conv2 = nn.Conv2d(16, 32, 3, padding=1)
        self.fc1 = nn.Linear(32 * 7 * 7, 128)
        self.fc2 = nn.Linear(128, 10)

    def forward(self, x):
        x = F.relu(self.conv1(x))
        x = F.max_pool2d(x, 2)  # 28 -> 14
        x = F.relu(self.conv2(x))
        x = F.max_pool2d(x, 2)  # 14 -> 7
        x = x.reshape(x.size(0), -1)
        x = F.relu(self.fc1(x))
        return self.fc2(x)


def get_model():
    return SimpleCNN().to(DEVICE)


def train_one_epoch(model, trainloader, optimizer, criterion):
    model.train()
    total_loss = 0.0
    for x, y in trainloader:
        x, y = x.to(DEVICE), y.to(DEVICE)
        optimizer.zero_grad()
        logits = model(x)
        loss = criterion(logits, y)
        loss.backward()
        optimizer.step()
        total_loss += loss.item() * x.size(0)
    return total_loss / len(trainloader.dataset)


@torch.no_grad()
def evaluate(model, testloader, criterion):
    model.eval()
    total_loss = 0.0
    correct = 0
    total = 0
    for x, y in testloader:
        x, y = x.to(DEVICE), y.to(DEVICE)
        logits = model(x)
        loss = criterion(logits, y)
        total_loss += loss.item() * x.size(0)

        preds = logits.argmax(dim=1)
        correct += (preds == y).sum().item()
        total += y.size(0)

    return total_loss / total, correct / total


def get_parameters(model):
    return [val.cpu().numpy() for _, val in model.state_dict().items()]


def set_parameters(model, parameters):
    state_dict = model.state_dict()
    keys = list(state_dict.keys())
    new_state_dict = {k: torch.tensor(v) for k, v in zip(keys, parameters)}
    model.load_state_dict(new_state_dict, strict=True)


class FlowerClient(fl.client.NumPyClient):
    def __init__(self, cid: int):
        self.cid = cid
        self.model = get_model()
        self.trainloader, self.testloader = get_client_loaders(cid)
        self.criterion = nn.CrossEntropyLoss()

    def get_parameters(self, config):
        return get_parameters(self.model)

    def fit(self, parameters, config):
        set_parameters(self.model, parameters)

        lr = float(config.get("lr", 0.01))
        local_epochs = int(config.get("local_epochs", 1))

        optimizer = torch.optim.SGD(self.model.parameters(), lr=lr, momentum=0.9)

        for _ in range(local_epochs):
            train_one_epoch(self.model, self.trainloader, optimizer, self.criterion)

        return get_parameters(self.model), len(self.trainloader.dataset), {}

    def evaluate(self, parameters, config):
        set_parameters(self.model, parameters)
        loss, acc = evaluate(self.model, self.testloader, self.criterion)
        return float(loss), len(self.testloader.dataset), {"accuracy": float(acc)}


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Flower MNIST client")
    parser.add_argument(
        "--cid",
        type=int,
        required=True,
        help=f"Client id (0..{NUM_CLIENTS-1})",
    )
    parser.add_argument(
        "--server_address",
        type=str,
        default="0.0.0.0:8080",
        help="Flower server address",
    )
    args = parser.parse_args()

    numpy_client_instance = FlowerClient(args.cid)

    fl.client.start_client(
        server_address=args.server_address,
        client=numpy_client_instance.to_client(),
    )
