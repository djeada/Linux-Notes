"""Figures for notes/infrastructure_as_code.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()
PACKAGES = "ansible ansible-lint"

# Eight servers (eight names for this machine), two tasks, five connections at a time.
FORKS = r"""
{
ssh-keygen -q -t ed25519 -N '' -f ~/.ssh/id_ed25519
cat ~/.ssh/id_ed25519.pub >> ~/.ssh/authorized_keys
echo "127.0.0.1 web1 web2 web3 web4 web5 web6 web7 web8" | sudo tee -a /etc/hosts
for i in 1 2 3 4 5 6 7 8; do ssh-keyscan -t ed25519 web$i >> ~/.ssh/known_hosts; done
cat > two.yml <<'E'
- name: Two tasks
  hosts: all
  gather_facts: false
  tasks:
    - name: First
      ansible.builtin.raw: >-
        s=$(date +%s.%N); sleep {{ 4 if inventory_hostname == "web2" else 1 }};
        echo "{{ run }},1,{{ inventory_hostname }},$s,$(date +%s.%N)" >> /tmp/log
    - name: Second
      ansible.builtin.raw: >-
        s=$(date +%s.%N); sleep 1; echo "{{ run }},2,{{ inventory_hostname }},$s,$(date +%s.%N)" >> /tmp/log
E
all=web1,web2,web3,web4,web5,web6,web7,web8
ansible all -i $all -m raw -a true
ansible-playbook -i $all -e run=linear two.yml
ANSIBLE_STRATEGY=free ansible-playbook -i $all -e run=free two.yml
} > setup.log 2>&1
cat /tmp/log
"""

# One plan that shows every combination of text, state and reality.
PLAN = r"""
{
V=1.13.13
curl -sfL https://github.com/opentofu/opentofu/releases/download/v$V/tofu_${V}_linux_amd64.tar.gz | sudo tar -xz -C /usr/local/bin tofu
text() {
    cat > main.tf <<E
terraform {
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
  }
}
resource "local_file" "shop" {
  for_each = toset([$1])
  filename = "shops/\${each.key}"
  content  = "open"
}
E
}
text '"same","changed","gone","removed"'
tofu init -no-color
tofu apply -no-color -auto-approve
printf closed > shops/changed
rm shops/gone
printf open > shops/by_hand
printf open > shops/forgotten
text '"same","changed","gone","new","forgotten"'
} > setup.log 2>&1
tofu plan -no-color
"""


def forks():
    lines = [line.split(",") for line in measure(__file__, "forks", FORKS, packages=PACKAGES).splitlines()]
    runs = {}
    for run, task, server, start, end in lines:
        runs.setdefault(run, []).append((int(task), int(server[3:]), float(start), float(end)))
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.5), sharey=True, sharex=True)
    titles = {"linear": "usual: task by task", "free": "strategy: free"}
    ends = {}
    for ax, (run, title) in zip(axes, titles.items(), strict=True):
        zero = min(row[2] for row in runs[run])
        for task, server, start, end in runs[run]:
            colour = C.blue if task == 1 else C.orange
            ax.barh(server, end - start, left=start - zero, height=0.62, color=colour)
        ends[run] = max(row[3] for row in runs[run]) - zero
        ax.set_title(title)
        ax.set_xlabel("seconds")
        ax.grid(visible=False, axis="y")
        ax.tick_params(axis="y", length=0)
        ax.axvline(ends[run], color=C.gray, lw=1.2, ls="--")
        ax.text(ends[run] + 0.1, 1, f"{ends[run]:.1f} s", va="center", color=C.gray, fontsize=10)
    axes[0].set_yticks(range(1, 9), [f"web{i}" for i in range(1, 9)], color=C.ink)
    axes[0].set_ylim(8.7, 0.3)
    axes[0].set_xlim(0, max(ends.values()) + 0.8)
    axes[1].plot([], [], color=C.blue, lw=8, label="first task")
    axes[1].plot([], [], color=C.orange, lw=8, label="second task")
    fig.legend(loc="upper center", bbox_to_anchor=(0.5, 1.06), ncol=2)
    fig.subplots_adjust(wspace=0.08)
    save(fig, __file__, "iac_forks.svg")
    return ends


def plan():
    output = measure(__file__, "plan", PLAN, packages=PACKAGES)
    rows = [
        ("same", "yes", "yes", "yes", "nothing has changed"),
        ("new", "yes", "", "", "a new line in the text"),
        ("removed", "", "yes", "yes", "a line was deleted"),
        ("gone", "yes", "yes", "", "somebody deleted the thing"),
        ("changed", "yes", "yes", "different", "somebody changed the thing"),
        ("by_hand", "", "", "yes", "made by hand"),
        ("forgotten", "yes", "", "yes", "the state is lost"),
    ]

    def proposal(name):
        key = f'local_file.shop["{name}"] '
        line = next((x for x in output.splitlines() if x.strip().startswith(f"# {key}")), "")
        for word, answer in [("destroyed", "delete"), ("replaced", "replace"), ("updated", "change"), ("created", "create")]:  # fmt: skip
            if word in line:
                return answer
        return "nothing"

    colours = {"create": C.blue, "delete": C.red, "replace": C.orange, "change": C.orange, "nothing": C.gray}
    fig, ax = plt.subplots(figsize=(9, 3.9))
    xs = [3.6, 4.7, 5.9, 7.5]
    for x, title in zip(xs, ["text", "state", "reality", "plan"], strict=True):
        ax.text(x, 0.85, title, ha="center", fontweight="bold")
    for i, (name, *has, story) in enumerate(rows):
        ax.axhline(-i + 0.5, color="#ebebeb", lw=1, zorder=0)
        ax.text(0, -i, story, va="center")
        for x, value in zip(xs, has, strict=False):
            if value:
                ax.scatter([x], [-i], s=150, color=C.orange if value == "different" else C.aqua, zorder=2)
            else:
                ax.scatter([x], [-i], s=150, facecolor="white", edgecolor=C.light, lw=1.5, zorder=2)
        answer = proposal(name)
        ax.text(xs[-1], -i, answer, ha="center", va="center", color=colours[answer], fontweight="bold")
    ax.set_xlim(-0.1, 8.3)
    ax.set_ylim(-6.6, 1.2)
    ax.axis("off")
    save(fig, __file__, "iac_plan.svg")
    return {row[0]: proposal(row[0]) for row in rows}


if __name__ == "__main__":
    print(forks())
    print(plan())
