"""Use the host's configured provider for one bounded Research model call."""


class DecisionAuthenticationExpired(ValueError):
    """A definite authentication rejection, never an uncertain model outcome."""


def refresh_legacy_subscription() -> bool:
    """Renew an old device session when the host still supports explicit renewal."""
    from services.agent import chatgpt_oauth

    refresh = getattr(chatgpt_oauth, "refresh_access_token", None)
    if not callable(refresh):
        # Official plan sign-in renews inside the host's request handler.
        return False
    refreshed, _ = refresh()
    return refreshed is True


def is_subscription_authentication_error(error: Exception) -> bool:
    """Recognize the new provider's typed auth failure without parsing its text."""
    from services.agent import chatgpt_oauth

    error_type = getattr(chatgpt_oauth, "ChatGptOAuthError", None)
    return isinstance(error_type, type) and isinstance(error, error_type)


def configured_model(model_id: int, *, max_output_tokens: int, timeout_seconds: int):
    """Resolve the pinned model and let the current host own its credentials."""
    from services.agent import builder, chatgpt_oauth

    resolved = builder.resolve_model(model_id)
    if resolved.id != model_id:
        raise ValueError("The configured research model changed")
    if (
        chatgpt_oauth.is_subscription_model(resolved.litellm_id)
        and callable(getattr(chatgpt_oauth, "refresh_access_token", None))
        and chatgpt_oauth.status().get("access_token_expired")
        and not refresh_legacy_subscription()
    ):
        raise DecisionAuthenticationExpired("The configured subscription needs sign-in")

    model = builder.build_model(resolved, reasoning_effort="low")
    model.max_tokens = max_output_tokens
    model.retries = 0
    model.retry_with_guidance = False
    model.request_params = {
        **(model.request_params or {}),
        "timeout": timeout_seconds,
        "num_retries": 0,
    }
    return resolved, model
