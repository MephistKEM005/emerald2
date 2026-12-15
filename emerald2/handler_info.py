from dataclasses import dataclass, field


def _response_property(code):
    return property(
        lambda info: info.response_models.get(code),
        lambda info, value: info.response_models.__setitem__(code, value),
    )


@dataclass
class HandlerInfo:
    path: str
    response_models: dict[int, type | dict | None] = field(default_factory=dict)
    request_model: type | None = None
    query_params: dict[str, bool] | None = None

    response_model_200 = _response_property(200)
    response_model_400 = _response_property(400)
    response_model_401 = _response_property(401)
    response_model_404 = _response_property(404)
    response_model_500 = _response_property(500)
    response_model_503 = _response_property(503)
