"""Delivery channels beyond in-app. Phase 6 registers Firebase here."""

CHANNELS = []


def register(channel):
    CHANNELS.append(channel)
    return channel
