"""Startet Hintergrundaufgaben im einzigen Web-Worker."""
from threading import Thread


def post_worker_init(worker):
    from app import db, run_bambuddy_sync, run_camera, run_spoolman_sync

    with db():
        pass
    Thread(target=run_bambuddy_sync, name="bambuddy-sync", daemon=True).start()
    Thread(target=run_spoolman_sync, name="spoolman-sync", daemon=True).start()
    Thread(target=run_camera, name="camera", daemon=True).start()
