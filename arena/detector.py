"""A small PyTorch network that scores how suspicious a payment is."""
import numpy as np
import torch
from torch import nn

torch.set_num_threads(1)  # small model: one thread is fast and keeps runs repeatable


class Detector:
    def __init__(self, normal, normal_check, fraud, false_alarm_budget=0.01, seed=0):
        torch.manual_seed(seed)
        x = np.vstack([normal, fraud])
        y = np.r_[np.zeros(len(normal)), np.ones(len(fraud))].astype(np.float32)
        self.mean, self.std = x.mean(0), x.std(0) + 1e-6
        self.net = nn.Sequential(nn.Linear(x.shape[1], 32), nn.ReLU(),
                                 nn.Linear(32, 32), nn.ReLU(), nn.Linear(32, 1))
        optimiser = torch.optim.Adam(self.net.parameters(), lr=0.01)
        # fraud is rare, so each fraud example counts for more
        loss_fn = nn.BCEWithLogitsLoss(pos_weight=torch.tensor(len(normal) / len(fraud)))
        xt, yt = self._scale(x), torch.from_numpy(y)
        for _ in range(10):
            for batch in torch.randperm(len(x)).split(512):
                optimiser.zero_grad()
                loss_fn(self.net(xt[batch]).squeeze(1), yt[batch]).backward()
                optimiser.step()
        # choose the cut-off so only this share of honest payments gets blocked
        self.threshold = float(np.quantile(self.risk(normal_check), 1 - false_alarm_budget))

    def _scale(self, x):
        return torch.from_numpy(((x - self.mean) / self.std).astype(np.float32))

    def risk(self, x):
        with torch.no_grad():
            return self.net(self._scale(x)).squeeze(1).numpy()

    def blocks(self, x):
        return self.risk(x) > self.threshold
