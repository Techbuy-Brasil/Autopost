# AutoPost - Automação Facebook & Instagram

Produto para agências e profissionais que precisam publicar posts
em múltiplos clientes no Facebook e Instagram via API oficial do Meta.

## Requisitos

- Python 3.8+
- Conta Facebook + Página criada
- Conta Instagram Business ou Creator conectada à Página
- App do Facebook em https://developers.facebook.com
- Access Token da Página com permissões:
  - `pages_manage_posts`
  - `pages_read_engagement`
  - `instagram_basic`
  - `instagram_content_publish`

## Instalação

```bash
cd automacao-redes
pip install -r requirements.txt
```

## Uso

### Gerenciar Clientes

```bash
# Adicionar cliente
python main.py clients add --id "cliente1" --nome "Cliente A" --page-id "123456" --instagram-id "789012" --access-token "EAA..."

# Listar clientes
python main.py clients list

# Ver detalhes
python main.py clients show cliente1

# Atualizar cliente
python main.py clients update --id cliente1 --nome "Novo Nome"

# Remover cliente
python main.py clients remove --id cliente1
```

### Publicar

```bash
# Publicar imagem local no Facebook + Instagram
python main.py publish cliente1 "C:\imagens\post.jpg" -c "Legenda do post"

# Publicar vídeo via URL
python main.py publish cliente1 "https://meusite.com/video.mp4" -c "Legenda"

# Publicar só no Facebook
python main.py publish cliente1 "post.jpg" -c "Legenda" --facebook-only

# Publicar só no Instagram
python main.py publish cliente1 "https://meusite.com/img.jpg" -c "Legenda" --instagram-only

# Publicar apenas texto no Facebook
python main.py publish cliente1 -c "Olá, mundo!"
```

## Fluxo para cada cliente

1. Criar App em developers.facebook.com
2. Gerar Access Token da Página (long-lived)
3. Vincular Instagram Business à Página
4. Obter Page ID e Instagram Business ID
5. Cadastrar no sistema com `clients add`

## Modelo de Negócio

Você pode vender como:

- **Produto avulso**: R$ X por licença (instalação única)
- **Assinatura mensal**: R$ X/mês por cliente cadastrado
- **Serviço gerenciado**: Você opera para o cliente e cobra por post

---

Desenvolvido por: Seu Nome / Sua Agência
