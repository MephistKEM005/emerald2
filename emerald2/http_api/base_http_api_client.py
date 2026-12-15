import json
import re
import sys
from threading import local
from urllib.parse import quote

import requests
from pydantic import BaseModel

from .log_to_allure import (
    attach_request,
    attach_response,
    is_sensitive,
    request_details,
    response_details,
)


def _mapping(value):
    return (
        value.model_dump(by_alias=True, exclude_none=True, mode="json")
        if isinstance(value, BaseModel)
        else value
    )


class BaseHttpApiClient:
    timeout = 10

    def __init__(self, base_url, headers=None, session=None, guest_session=None):
        self.base_url = base_url
        self._headers = dict(headers or {})
        self._local = local()
        self._provided = {"session": session, "guest_session": guest_session}

    def _session(self, name):
        provided = self._provided[name]
        if provided is not None:
            return provided
        existing = getattr(self._local, name, None)
        if existing is None:
            existing = requests.Session()
            existing.headers.update(
                {
                    key: value
                    for key, value in self._headers.items()
                    if name == "session" or not is_sensitive(key)
                }
            )
            setattr(self._local, name, existing)
        return existing

    @property
    def session(self):
        return self._session("session")

    @session.setter
    def session(self, value):
        self._provided["session"] = value

    @property
    def guest_session(self):
        return self._session("guest_session")

    @guest_session.setter
    def guest_session(self, value):
        self._provided["guest_session"] = value

    def close(self):
        for name in self._provided:
            session = getattr(self._local, name, None)
            if session is not None:
                session.close()
                delattr(self._local, name)

    def request(
        self,
        method,
        uri,
        headers=None,
        data=None,
        params=None,
        need_log=False,
        need_allure_log=True,
        check_status=200,
        to_json=False,
        verify=False,
        timeout=10,
        files=None,
        use_guest_session=False,
        *,
        path_params=None,
    ):
        if path_params is not None:
            uri = re.sub(
                r"\{([^{}]+)\}",
                lambda field: quote(str(path_params[field[1]]), safe=""),
                uri,
            )
        session = self.guest_session if use_guest_session else self.session
        url = f"{self.base_url.rstrip('/')}/{uri.lstrip('/')}"
        request_headers = headers
        headers = requests.structures.CaseInsensitiveDict(
            {
                key: value
                for key, value in self._headers.items()
                if not use_guest_session or not is_sensitive(key)
            }
        )
        headers.update(session.headers)
        headers.update(_mapping(request_headers) or {})
        data = _mapping(data)
        if files:
            headers["Content-Type"] = None
        options = (
            {"json": data} if isinstance(data, dict) and not files else {"data": data}
        )
        prepared = session.prepare_request(
            requests.Request(
                method,
                url,
                headers=headers,
                params=_mapping(params),
                files=files,
                **options,
            )
        )
        if need_allure_log:
            attach_request(prepared)
        if need_log:
            print(
                json.dumps(request_details(prepared), ensure_ascii=False),
                file=sys.stderr,
            )
        settings = session.merge_environment_settings(
            prepared.url, {}, None, verify, None
        )
        response = session.send(prepared, timeout=timeout or self.timeout, **settings)
        if need_allure_log:
            attach_response(response)
        if need_log:
            print(
                json.dumps(response_details(response), ensure_ascii=False),
                file=sys.stderr,
            )
        if check_status is not None and response.status_code != check_status:
            raise requests.HTTPError(
                f"Expected HTTP {check_status}, got {response.status_code}",
                response=response,
                request=prepared,
            )
        return response.json() if to_json else response

    def get(
        self,
        uri,
        headers=None,
        params=None,
        need_log=False,
        check_status=200,
        verify=False,
        timeout=10,
        use_guest_session=False,
        need_allure_log=True,
        to_json=True,
    ):
        return self.request(
            "get",
            uri,
            headers,
            params=params,
            need_log=need_log,
            check_status=check_status,
            verify=verify,
            timeout=timeout,
            use_guest_session=use_guest_session,
            need_allure_log=need_allure_log,
            to_json=to_json,
        )

    def post(
        self,
        uri,
        headers=None,
        params=None,
        data=None,
        need_log=False,
        check_status=200,
        verify=False,
        timeout=10,
        files=None,
        use_guest_session=False,
        need_allure_log=True,
        to_json=True,
    ):
        return self.request(
            "post",
            uri,
            headers,
            data,
            params,
            need_log,
            need_allure_log,
            check_status,
            to_json,
            verify,
            timeout,
            files,
            use_guest_session,
        )

    def put(
        self,
        uri,
        headers=None,
        params=None,
        data=None,
        need_log=False,
        check_status=200,
        verify=False,
        timeout=10,
        use_guest_session=False,
        need_allure_log=True,
        to_json=True,
    ):
        return self.request(
            "put",
            uri,
            headers,
            data,
            params,
            need_log,
            need_allure_log,
            check_status,
            to_json,
            verify,
            timeout,
            use_guest_session=use_guest_session,
        )

    def delete(
        self,
        uri,
        headers=None,
        params=None,
        data=None,
        need_log=False,
        check_status=200,
        verify=False,
        timeout=10,
        use_guest_session=False,
        need_allure_log=True,
        to_json=True,
    ):
        return self.request(
            "delete",
            uri,
            headers,
            data,
            params,
            need_log,
            need_allure_log,
            check_status,
            to_json,
            verify,
            timeout,
            use_guest_session=use_guest_session,
        )
