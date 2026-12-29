"""Use the host's configured provider for one bounded Research model call."""


class DecisionAuthenticationExpired(ValueError):
    """A definite authentication rejection, never an uncertain model outcome."""


def is_subscription_authentication_error(error: Exception) -> bool:
    """Recognize the new provider's typed auth failure without parsing its text."""
    from services.agent import chatgpt_oauth

    return isinstance(error, chatgpt_oauth.ChatGptOAuthError) and not error.transient


def configured_model(model_id: int, *, max_output_tokens: int, timeout_seconds: int):
    """Resolve the pinned model and let the current host own its credentials."""
    from services.agent import builder

    try:
        resolved = builder.resolve_model(model_id)
        if resolved.id != model_id:
            raise ValueError("The configured research model changed")
        model = builder.build_model(resolved, reasoning_effort="low")
    except builder.MissingCredential:
        raise DecisionAuthenticationExpired(
            "The configured model needs sign-in or a valid API credential"
        ) from None
    model.max_tokens = max_output_tokens
    model.retries = 0
    model.retry_with_guidance = False
    model.request_params = {
        **(model.request_params or {}),
        "timeout": timeout_seconds,
        "num_retries": 0,
    }
    return resolved, model
