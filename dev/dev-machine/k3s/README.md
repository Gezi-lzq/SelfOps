# k3s 管理模式

用于记录 `gezi-dev` 单机 k3s 的应用管理方式。

## 目录

```text
k3s/
├── README.md
└── examples/
    ├── whoami-ingress.yaml
    └── redis-statefulset.yaml
```

后续长期服务可以按应用放到 `apps/<name>/`，临时实验只保留必要模板和结论。

## 操作模式

1. 所有资源先写成 manifest 或 Helm values，再执行。
2. 部署前先看 diff：

```bash
kubectl diff -f dev/dev-machine/k3s/examples/whoami-ingress.yaml
```

3. 部署使用：

```bash
kubectl apply -f dev/dev-machine/k3s/examples/whoami-ingress.yaml
```

4. 检查使用：

```bash
kubectl -n dev-machine-lab get deploy,svc,ingress,pod -o wide
kubectl -n dev-machine-lab get sts,pod,pvc,pv -o wide
```

5. 清理必须显式处理 PVC：

```bash
kubectl delete namespace dev-machine-lab --wait=true
```

或只删除 StatefulSet 时，再手动删除 PVC：

```bash
kubectl -n dev-machine-lab delete statefulset redis --wait=true
kubectl -n dev-machine-lab delete pvc data-redis-0 --wait=true
```

## 实验结论

- Traefik 会自动接管 Ingress。
- 通过 NetBird IP 访问时，使用 Host header 即可命中对应 Ingress。
- `local-path` PVC 会创建目录到 `/data/volumes/k3s`。
- 删除 StatefulSet 不会自动删除它创建的 PVC。
- 删除 PVC 后，local-path 目录会回收。

## 访问约定

内网服务默认走 Traefik + NetBird。

示例：

```bash
curl -H "Host: whoami.gezi-dev.local" http://100.117.255.204/
```

k3s 默认通过 Traefik 和 NetBird 私网访问。公网服务使用[独立域名与 Named Tunnel](../terraform/cloudflare/)，不直接暴露 k3s Ingress。
