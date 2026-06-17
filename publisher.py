import os
import time
import requests

API_VERSION = "v22.0"
BASE_URL = f"https://graph.facebook.com/{API_VERSION}"


class PublishError(Exception):
    pass


class Publisher:
    def __init__(self, access_token, page_id, instagram_id=None):
        self.access_token = access_token
        self.page_id = page_id
        self.instagram_id = instagram_id
        self.session = requests.Session()

    def _graph_url(self, endpoint):
        return f"{BASE_URL}/{endpoint}"

    def _get(self, endpoint, params=None):
        if params is None:
            params = {}
        params["access_token"] = self.access_token
        resp = self.session.get(self._graph_url(endpoint), params=params)
        data = resp.json()
        if "error" in data:
            raise PublishError(f"GET {endpoint}: {data['error']['message']}")
        return data

    def _post(self, endpoint, data=None, files=None):
        if data is None:
            data = {}
        data["access_token"] = self.access_token
        resp = self.session.post(self._graph_url(endpoint), data=data, files=files)
        result = resp.json()
        if "error" in result:
            raise PublishError(f"POST {endpoint}: {result['error']['message']}")
        return result

    # ── Facebook Page ──────────────────────────────────────────

    def publish_facebook_photo(self, image_path, caption="", schedule_time=None):
        if not os.path.exists(image_path):
            raise PublishError(f"Arquivo não encontrado: {image_path}")
        with open(image_path, "rb") as f:
            files = {"source": f}
            data = {"message": caption} if caption else {}
            if schedule_time:
                data["published"] = "false"
                data["scheduled_publish_time"] = str(int(schedule_time))
            result = self._post(f"{self.page_id}/photos", data=data, files=files)
        return result.get("id")

    def publish_facebook_video(self, video_path, caption="", schedule_time=None):
        if not os.path.exists(video_path):
            raise PublishError(f"Arquivo não encontrado: {video_path}")
        with open(video_path, "rb") as f:
            files = {"source": f}
            data = {"description": caption} if caption else {}
            if schedule_time:
                data["published"] = "false"
                data["scheduled_publish_time"] = str(int(schedule_time))
            result = self._post(f"{self.page_id}/videos", data=data, files=files)
        return result.get("id")

    def publish_facebook_text(self, message, schedule_time=None):
        data = {"message": message}
        if schedule_time:
            data["published"] = "false"
            data["scheduled_publish_time"] = str(int(schedule_time))
        result = self._post(f"{self.page_id}/feed", data=data)
        return result.get("id")

    def publish_facebook_album(self, image_paths, caption="", schedule_time=None):
        ids = []
        for path in image_paths:
            pid = self.publish_facebook_photo(path, caption, schedule_time)
            ids.append(pid)
            print(f"    Foto publicada: {pid}")
        return ids

    # ── Instagram Business ─────────────────────────────────────

    def _create_media_container(self, media_type, media_url, caption="",
                                 share_to_feed=None):
        data = {"caption": caption}
        if media_type in ("IMAGE", "STORIES"):
            data["media_type"] = media_type
            data["image_url"] = media_url
        elif media_type == "VIDEO":
            data["media_type"] = "VIDEO"
            data["video_url"] = media_url
        elif media_type == "REELS":
            data["media_type"] = "REELS"
            data["video_url"] = media_url
            if share_to_feed is not None:
                data["share_to_feed"] = str(share_to_feed).lower()
        result = self._post(f"{self.instagram_id}/media", data=data)
        return result.get("id")

    def _publish_container(self, container_id):
        result = self._post(
            f"{self.instagram_id}/media_publish",
            data={"creation_id": container_id},
        )
        return result.get("id")

    def _wait_for_container_status(self, container_id, timeout=120, interval=3):
        start = time.time()
        while time.time() - start < timeout:
            status = self._get(f"{container_id}",
                               params={"fields": "status_code"})
            code = status.get("status_code")
            if code == "FINISHED":
                return True
            elif code == "ERROR":
                raise PublishError(
                    f"Container {container_id} falhou com status ERROR")
            time.sleep(interval)
        raise PublishError(f"Container {container_id} nao finalizou em {timeout}s")

    def publish_instagram_photo(self, image_url, caption=""):
        container_id = self._create_media_container("IMAGE", image_url, caption)
        print(f"  Container de imagem criado: {container_id}")
        self._wait_for_container_status(container_id)
        media_id = self._publish_container(container_id)
        print(f"  Imagem publicada no Instagram: {media_id}")
        return media_id

    def publish_instagram_video(self, video_url, caption=""):
        container_id = self._create_media_container("VIDEO", video_url, caption)
        print(f"  Container de vídeo criado: {container_id}")
        self._wait_for_container_status(container_id)
        media_id = self._publish_container(container_id)
        print(f"  Vídeo publicado no Instagram: {media_id}")
        return media_id

    def publish_instagram_carousel(self, image_urls, caption=""):
        child_ids = []
        for url in image_urls:
            data = {
                "media_type": "IMAGE",
                "image_url": url,
                "is_carousel_item": "true",
            }
            result = self._post(f"{self.instagram_id}/media", data=data)
            cid = result.get("id")
            print(f"  Item carrossel criado: {cid}")
            child_ids.append(cid)

        data = {
            "media_type": "CAROUSEL",
            "children": ",".join(child_ids),
            "caption": caption,
        }
        result = self._post(f"{self.instagram_id}/media", data=data)
        container_id = result.get("id")
        print(f"  Container carrossel criado: {container_id}")
        self._wait_for_container_status(container_id)
        media_id = self._publish_container(container_id)
        print(f"  Carrossel publicado: {media_id}")
        return media_id

    def publish_instagram_story(self, media_url, caption=""):
        container_id = self._create_media_container("STORIES", media_url, caption)
        print(f"  Container story criado: {container_id}")
        self._wait_for_container_status(container_id)
        media_id = self._publish_container(container_id)
        print(f"  Story publicado: {media_id}")
        return media_id

    def publish_instagram_reel(self, video_url, caption="", share_to_feed=True):
        container_id = self._create_media_container(
            "REELS", video_url, caption, share_to_feed
        )
        print(f"  Container reel criado: {container_id}")
        self._wait_for_container_status(container_id)
        media_id = self._publish_container(container_id)
        print(f"  Reel publicado: {media_id}")
        return media_id

    # ── Upload helper (mídia local → URL hospedada) ────────────

    @staticmethod
    def _upload_to_tmp(file_path):
        print("  Enviando arquivo para hospedagem gratuita...")
        with open(file_path, "rb") as f:
            resp = requests.post(
                "https://catbox.moe/user/api.php",
                data={"reqtype": "fileupload"},
                files={"fileToUpload": f},
                timeout=300,
            )
        url = resp.text.strip()
        if not url.startswith("http"):
            raise PublishError(
                "Falha ao fazer upload. Tente usar uma URL pública diretamente."
            )
        print(f"  Arquivo hospedado em: {url}")
        return url

    def upload_to_tmp_file(self, file_path):
        if file_path.startswith(("http://", "https://")):
            return file_path
        if not os.path.exists(file_path):
            raise PublishError(f"Arquivo não encontrado: {file_path}")
        return self._upload_to_tmp(file_path)

    # ── Publicação combinada ───────────────────────────────────

    def publish_crosspost(self, media_path, caption="", to_facebook=True,
                          to_instagram=True, schedule_time=None,
                          post_type="feed"):
        results = {}

        if to_facebook and media_path and post_type == "feed":
            ext = os.path.splitext(media_path)[1].lower()
            img_exts = {".jpg", ".jpeg", ".png", ".gif", ".webp"}
            vid_exts = {".mp4", ".mov", ".avi", ".mkv", ".webm"}

            if ext in img_exts:
                fb_id = self.publish_facebook_photo(media_path, caption, schedule_time)
                results["facebook_photo_id"] = fb_id
                print(f"  Facebook foto publicada: {fb_id}")
            elif ext in vid_exts:
                fb_id = self.publish_facebook_video(media_path, caption, schedule_time)
                results["facebook_video_id"] = fb_id
                print(f"  Facebook vídeo publicado: {fb_id}")

        if to_instagram and self.instagram_id and media_path:
            media_url = self.upload_to_tmp_file(media_path)

            if post_type == "story":
                ig_id = self.publish_instagram_story(media_url, caption)
                results["instagram_story_id"] = ig_id
            elif post_type == "reel":
                ig_id = self.publish_instagram_reel(media_url, caption)
                results["instagram_reel_id"] = ig_id
            else:
                ext = os.path.splitext(media_url)[1].lower()
                img_exts = {".jpg", ".jpeg", ".png", ".gif", ".webp"}
                if ext in img_exts:
                    ig_id = self.publish_instagram_photo(media_url, caption)
                    results["instagram_media_id"] = ig_id
                else:
                    ig_id = self.publish_instagram_video(media_url, caption)
                    results["instagram_media_id"] = ig_id

        return results

    def publish_album(self, image_paths, caption="", to_facebook=True,
                      to_instagram=True, schedule_time=None):
        results = {}
        if to_facebook:
            fb_ids = self.publish_facebook_album(image_paths, caption, schedule_time)
            results["facebook_ids"] = fb_ids
        if to_instagram and self.instagram_id:
            urls = [self.upload_to_tmp_file(p) for p in image_paths]
            ig_id = self.publish_instagram_carousel(urls, caption)
            results["instagram_media_id"] = ig_id
        return results
