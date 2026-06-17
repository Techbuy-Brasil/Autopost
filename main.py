#!/usr/bin/env python3
import sys
import argparse
from config_manager import (
    list_clients, add_client, update_client,
    remove_client, get_client
)
from publisher import Publisher, PublishError

COLOR_RESET = "\033[0m"
COLOR_CYAN = "\033[96m"
COLOR_GREEN = "\033[92m"
COLOR_RED = "\033[91m"
COLOR_YELLOW = "\033[93m"


def print_banner():
    print(f"""{COLOR_CYAN}
+------------------------------------+
|       AutoPost - Redes Sociais      |
|    Publicacao Facebook & Instagram  |
+------------------------------------+{COLOR_RESET}
""")


def cmd_clients(args):
    if args.action == "list":
        list_clients()
    elif args.action == "add":
        add_client(args.id, args.nome, args.page_id,
                   args.instagram_id, args.access_token)
    elif args.action == "update":
        kw = {}
        if args.nome:
            kw["nome"] = args.nome
        if args.page_id:
            kw["page_id"] = args.page_id
        if args.instagram_id:
            kw["instagram_id"] = args.instagram_id
        if args.access_token:
            kw["access_token"] = args.access_token
        update_client(args.id, **kw)
    elif args.action == "remove":
        confirm = input(f"Remover cliente '{args.id}'? (s/N): ")
        if confirm.lower() == "s":
            remove_client(args.id)
    elif args.action == "show":
        c = get_client(args.id)
        if c:
            print(f"ID:           {args.id}")
            for k, v in c.items():
                v_str = v[:50] + "..." if isinstance(v, str) and len(v) > 50 else v
                print(f"  {k}: {v_str}")
        else:
            print(f"Cliente '{args.id}' não encontrado.")


def _schedule_to_timestamp(schedule_str):
    from datetime import datetime
    try:
        dt = datetime.strptime(schedule_str, "%d/%m/%Y %H:%M")
        return dt.timestamp()
    except ValueError:
        print(f"{COLOR_RED}Formato inválido. Use: DD/MM/AAAA HH:MM{COLOR_RESET}")
        sys.exit(1)


def cmd_publish(args):
    client = get_client(args.client_id)
    if not client:
        print(f"{COLOR_RED}Cliente '{args.client_id}' não encontrado.{COLOR_RESET}")
        sys.exit(1)

    schedule_time = _schedule_to_timestamp(args.schedule) if args.schedule else None

    pub = Publisher(
        access_token=client["access_token"],
        page_id=client["page_id"],
        instagram_id=client.get("instagram_id"),
    )

    to_fb = not args.instagram_only
    to_ig = not args.facebook_only

    print(f"\n{COLOR_YELLOW}Publicando para {client['nome']}...{COLOR_RESET}")
    if to_fb:
        print(f"  → Facebook")
    if to_ig and client.get("instagram_id"):
        print(f"  → Instagram")
    if schedule_time:
        from datetime import datetime
        dt = datetime.fromtimestamp(schedule_time)
        print(f"  → Agendado para: {dt.strftime('%d/%m/%Y %H:%M')}")
    print()

    try:
        if args.album:
            import os as _os
            paths = [p.strip() for p in args.album.split(";")]
            for p in paths:
                if not p.startswith(("http://", "https://")) and not _os.path.exists(p):
                    print(f"{COLOR_RED}Arquivo não encontrado: {p}{COLOR_RESET}")
                    sys.exit(1)
            result = pub.publish_album(
                image_paths=paths,
                caption=args.caption or "",
                to_facebook=to_fb,
                to_instagram=to_ig,
                schedule_time=schedule_time,
            )
        elif args.media:
            media = args.media
            if not media.startswith(("http://", "https://")):
                import os as _os
                if not _os.path.exists(media):
                    print(f"{COLOR_RED}Arquivo não encontrado: {media}{COLOR_RESET}")
                    sys.exit(1)
            post_type = args.type if args.type in ("story", "reel") else "feed"
            result = pub.publish_crosspost(
                media_path=media,
                caption=args.caption or "",
                to_facebook=to_fb,
                to_instagram=to_ig,
                schedule_time=schedule_time,
                post_type=post_type,
            )
        else:
            if to_fb:
                pid = pub.publish_facebook_text(args.caption or "", schedule_time)
                print(f"  Facebook texto publicado: {pid}")
            if to_ig and client.get("instagram_id"):
                print("  Instagram não suporta publicação só de texto sem mídia.")
        print(f"\n{COLOR_GREEN}Publicação concluída!{COLOR_RESET}")
    except PublishError as e:
        print(f"\n{COLOR_RED}Erro na publicação: {e}{COLOR_RESET}")
        sys.exit(1)


def main():
    print_banner()

    parser = argparse.ArgumentParser(
        description="AutoPost - Automação de publicação Facebook e Instagram"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # ── clients ──
    p_clients = sub.add_parser("clients", help="Gerenciar clientes")
    p_clients.add_argument(
        "action", choices=["list", "add", "update", "remove", "show"],
        help="Ação"
    )
    p_clients.add_argument("--id", required=False, help="ID do cliente")
    p_clients.add_argument("--nome", help="Nome do cliente")
    p_clients.add_argument("--page-id", help="ID da página do Facebook")
    p_clients.add_argument("--instagram-id", help="ID da conta Instagram Business")
    p_clients.add_argument("--access-token", help="Access Token da página")

    # ── publish ──
    p_pub = sub.add_parser("publish", help="Publicar mídia")
    p_pub.add_argument("client_id", help="ID do cliente")
    p_pub.add_argument("media", nargs="?", default="",
                       help="Caminho do arquivo ou URL da mídia")
    p_pub.add_argument("--caption", "-c", default="", help="Legenda do post")
    p_pub.add_argument("--schedule", "-s", default="",
                       help="Agendar publicação. Formato: DD/MM/AAAA HH:MM")
    p_pub.add_argument("--album", "-a", default="",
                       help="Multiplas imagens separadas por ; (ex: foto1.jpg;foto2.jpg)")
    p_pub.add_argument("--facebook-only", action="store_true",
                       help="Publicar apenas no Facebook")
    p_pub.add_argument("--instagram-only", action="store_true",
                       help="Publicar apenas no Instagram")
    p_pub.add_argument("--type", "-t", default="feed",
                       choices=["feed", "story", "reel"],
                       help="Tipo de post no Instagram: feed, story ou reel")

    args = parser.parse_args()

    if args.command == "clients":
        cmd_clients(args)
    elif args.command == "publish":
        cmd_publish(args)


if __name__ == "__main__":
    main()
