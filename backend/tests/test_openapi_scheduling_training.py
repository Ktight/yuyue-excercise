from django.urls import get_resolver
from drf_spectacular.generators import SchemaGenerator


def schema():
    return SchemaGenerator(patterns=get_resolver().url_patterns).get_schema(request=None, public=True)


def resolve(value, candidate):
    while "$ref" in candidate:
        candidate = value["components"]["schemas"][candidate["$ref"].rsplit("/", 1)[-1]]
    return candidate


OPERATIONS = {
    "/api/v1/courses": {"get", "post"},
    "/api/v1/courses/{course_id}": {"get", "patch"},
    "/api/v1/courses/{course_id}/cancellation": {"post"},
    "/api/v1/venues/{venue_id}/availability": {"get"},
    "/api/v1/venues/{venue_id}/courses": {"get"},
    "/api/v1/training-plans": {"get"},
    "/api/v1/members/{member_id}/training-plan": {"get", "put"},
    "/api/v1/training-records": {"get"},
    "/api/v1/training-records/{record_id}": {"get", "patch"},
    "/api/v1/courses/{course_id}/training-record": {"get", "post"},
    "/api/v1/training-records/{record_id}/media": {"get", "post"},
    "/api/v1/training-records/{record_id}/media-order": {"put"},
    "/api/v1/training-records/{record_id}/media/{media_id}": {"get", "delete"},
}


STATUS_CODES = {
    ("/api/v1/courses", "get"): {200, 400, 401, 500},
    ("/api/v1/courses", "post"): {201, 400, 401, 403, 409, 415, 500},
    ("/api/v1/courses/{course_id}", "get"): {200, 400, 401, 404, 500},
    ("/api/v1/courses/{course_id}", "patch"): {200, 400, 401, 403, 404, 409, 415, 500},
    ("/api/v1/courses/{course_id}/cancellation", "post"): {200, 400, 401, 403, 404, 409, 415, 500},
    ("/api/v1/venues/{venue_id}/availability", "get"): {200, 400, 401, 403, 404, 500},
    ("/api/v1/venues/{venue_id}/courses", "get"): {200, 400, 401, 403, 404, 500},
    ("/api/v1/training-plans", "get"): {200, 400, 401, 500},
    ("/api/v1/members/{member_id}/training-plan", "get"): {200, 400, 401, 404, 500},
    ("/api/v1/members/{member_id}/training-plan", "put"): {200, 400, 401, 403, 404, 409, 415, 500},
    ("/api/v1/training-records", "get"): {200, 400, 401, 500, 503},
    ("/api/v1/training-records/{record_id}", "get"): {200, 400, 401, 404, 500, 503},
    ("/api/v1/training-records/{record_id}", "patch"): {200, 400, 401, 403, 404, 409, 415, 500, 503},
    ("/api/v1/courses/{course_id}/training-record", "get"): {200, 400, 401, 404, 500, 503},
    ("/api/v1/courses/{course_id}/training-record", "post"): {201, 400, 401, 403, 404, 409, 415, 500, 503},
    ("/api/v1/training-records/{record_id}/media", "get"): {200, 400, 401, 404, 500, 503},
    ("/api/v1/training-records/{record_id}/media", "post"): {201, 400, 401, 403, 404, 409, 413, 415, 500, 503},
    ("/api/v1/training-records/{record_id}/media-order", "put"): {200, 400, 401, 403, 404, 409, 415, 500, 503},
    ("/api/v1/training-records/{record_id}/media/{media_id}", "get"): {200, 400, 401, 404, 500, 503},
    ("/api/v1/training-records/{record_id}/media/{media_id}", "delete"): {204, 400, 401, 403, 404, 409, 500, 503},
}


REQUESTS = {
    ("/api/v1/courses", "post"): ({"title", "description", "practice_reminder", "coach_id", "member_id", "member_ids", "venue_id", "starts_at", "ends_at"}, {"coach_id", "member_id", "venue_id", "starts_at", "ends_at"}),
    ("/api/v1/courses/{course_id}", "patch"): ({"title", "description", "practice_reminder", "coach_id", "member_id", "member_ids", "venue_id", "starts_at", "ends_at"}, set()),
    ("/api/v1/courses/{course_id}/cancellation", "post"): ({"cancellation_reason"}, set()),
    ("/api/v1/members/{member_id}/training-plan", "put"): ({"content"}, {"content"}),
    ("/api/v1/training-records/{record_id}", "patch"): ({"action_teaching", "exercise_rationale", "diet_guidance", "completion_notes", "follow_up_advice"}, set()),
    ("/api/v1/courses/{course_id}/training-record", "post"): ({"action_teaching", "exercise_rationale", "diet_guidance", "completion_notes", "follow_up_advice"}, set()),
    ("/api/v1/training-records/{record_id}/media", "post"): ({"file"}, {"file"}),
    ("/api/v1/training-records/{record_id}/media-order", "put"): ({"media_ids"}, {"media_ids"}),
}


SUCCESS_COMPONENT = {
    ("/api/v1/courses", "get"): (200, "CourseListEnvelope"),
    ("/api/v1/courses", "post"): (201, "CourseEnvelope"),
    ("/api/v1/courses/{course_id}", "get"): (200, "CourseEnvelope"),
    ("/api/v1/courses/{course_id}", "patch"): (200, "CourseEnvelope"),
    ("/api/v1/courses/{course_id}/cancellation", "post"): (200, "CourseEnvelope"),
    ("/api/v1/venues/{venue_id}/availability", "get"): (200, "AvailabilityEnvelope"),
    ("/api/v1/venues/{venue_id}/courses", "get"): (200, "CourseListEnvelope"),
    ("/api/v1/training-plans", "get"): (200, "TrainingPlanListEnvelope"),
    ("/api/v1/members/{member_id}/training-plan", "get"): (200, "TrainingPlanEnvelope"),
    ("/api/v1/members/{member_id}/training-plan", "put"): (200, "TrainingPlanEnvelope"),
    ("/api/v1/training-records", "get"): (200, "TrainingRecordListEnvelope"),
    ("/api/v1/training-records/{record_id}", "get"): (200, "TrainingRecordEnvelope"),
    ("/api/v1/training-records/{record_id}", "patch"): (200, "TrainingRecordEnvelope"),
    ("/api/v1/courses/{course_id}/training-record", "get"): (200, "TrainingRecordEnvelope"),
    ("/api/v1/courses/{course_id}/training-record", "post"): (201, "TrainingRecordEnvelope"),
    ("/api/v1/training-records/{record_id}/media", "get"): (200, "TrainingMediaListEnvelope"),
    ("/api/v1/training-records/{record_id}/media", "post"): (201, "TrainingMediaEnvelope"),
    ("/api/v1/training-records/{record_id}/media-order", "put"): (200, "TrainingMediaOrderEnvelope"),
    ("/api/v1/training-records/{record_id}/media/{media_id}", "get"): (200, "TrainingMediaEnvelope"),
}


AUTHORIZATION = {
    ("/api/v1/courses", "get"): (("owner", "coach", "member"), "owner_all;coach_assigned_courses;member_own_courses", False, None, False),
    ("/api/v1/courses", "post"): (("owner",), "owner_global", False, "owner_only", True),
    ("/api/v1/courses/{course_id}", "get"): (("owner", "coach", "member"), "owner_all;coach_assigned_courses;member_own_courses", True, None, False),
    ("/api/v1/courses/{course_id}", "patch"): (("owner", "coach", "member"), "owner_all;coach_assigned_courses;member_own_courses", True, "owner_only", True),
    ("/api/v1/courses/{course_id}/cancellation", "post"): (("owner", "coach", "member"), "owner_all;coach_assigned_courses;member_own_courses", True, "owner_only", True),
    ("/api/v1/venues/{venue_id}/availability", "get"): (("owner",), "owner_only", True, "owner_only", False, True),
    ("/api/v1/venues/{venue_id}/courses", "get"): (("owner",), "owner_only", True, "owner_only", False, True),
    ("/api/v1/training-plans", "get"): (("owner", "coach", "member"), "owner_all;coach_current_members;member_self", False, None, False),
    ("/api/v1/members/{member_id}/training-plan", "get"): (("owner", "coach", "member"), "owner_all;coach_current_members;member_self", True, None, False),
    ("/api/v1/members/{member_id}/training-plan", "put"): (("owner", "coach", "member"), "owner_all;coach_current_members;member_self", True, "current_coach_only;owner_plus_coach_only_when_current_coach", True),
    ("/api/v1/training-records", "get"): (("owner", "coach", "member"), "owner_all;coach_course_scope;member_course_scope", False, None, False),
    ("/api/v1/training-records/{record_id}", "get"): (("owner", "coach", "member"), "owner_all;coach_course_scope;member_course_scope", True, None, False),
    ("/api/v1/training-records/{record_id}", "patch"): (("owner", "coach", "member"), "owner_all;coach_course_scope;member_course_scope", True, "course_coach_only;owner_plus_coach_only_when_course_coach", True),
    ("/api/v1/courses/{course_id}/training-record", "get"): (("owner", "coach", "member"), "owner_all;coach_course_scope;member_course_scope", True, None, False),
    ("/api/v1/courses/{course_id}/training-record", "post"): (("owner", "coach", "member"), "owner_all;coach_course_scope;member_course_scope", True, "course_coach_only;owner_plus_coach_only_when_course_coach", True),
    ("/api/v1/training-records/{record_id}/media", "get"): (("owner", "coach", "member"), "owner_all;coach_course_scope;member_course_scope", True, None, False),
    ("/api/v1/training-records/{record_id}/media", "post"): (("owner", "coach", "member"), "owner_all;coach_course_scope;member_course_scope", True, "course_coach_only;owner_plus_coach_only_when_course_coach", True),
    ("/api/v1/training-records/{record_id}/media-order", "put"): (("owner", "coach", "member"), "owner_all;coach_course_scope;member_course_scope", True, "course_coach_only;owner_plus_coach_only_when_course_coach", True),
    ("/api/v1/training-records/{record_id}/media/{media_id}", "get"): (("owner", "coach", "member"), "owner_all;coach_course_scope;member_course_scope", True, None, False),
    ("/api/v1/training-records/{record_id}/media/{media_id}", "delete"): (("owner", "coach", "member"), "owner_all;coach_course_scope;member_course_scope", True, "course_coach_only;owner_plus_coach_only_when_course_coach", True),
}


def test_real_scheduling_training_paths_methods_and_operation_ids_are_frozen():
    value = schema(); ids = []
    for path, methods in OPERATIONS.items():
        assert {method for method in value["paths"][path] if method != "parameters"} == methods
        ids.extend(value["paths"][path][method]["operationId"] for method in methods)
    assert len(ids) == len(set(ids))
    assert "delete" not in value["paths"]["/api/v1/training-records/{record_id}"]


def test_ids_times_pagination_and_production_media_contract_is_exact():
    value = schema(); components = value["components"]["schemas"]
    for name in ("Course", "TrainingPlan", "TrainingRecord", "TrainingMedia"):
        component = components[name]
        for field in (key for key in component["properties"] if key == "id" or key.endswith("_id")):
            assert component["properties"][field]["type"] == "string"
    for name in ("Course", "TrainingPlan", "TrainingRecord", "TrainingMedia"):
        for field, item in components[name]["properties"].items():
            if field.endswith("_at") or field in {"starts_at", "ends_at"}:
                assert item["type"] == "string" and item["format"] == "date-time"
                assert item["pattern"].endswith("Z$")
    assert resolve(value, components["TrainingRecord"]["properties"]["schedule_status"])["enum"] == ["scheduled", "cancelled"]
    assert resolve(value, components["TrainingRecord"]["properties"]["display_status"])["enum"] == ["scheduled", "in_progress", "finished", "cancelled"]
    for path in ("/api/v1/courses", "/api/v1/training-plans", "/api/v1/training-records", "/api/v1/training-records/{record_id}/media"):
        params = {item["name"]: item for item in value["paths"][path]["get"]["parameters"]}
        assert params["page_size"]["schema"]["minimum"] == 1
        assert params["page_size"]["schema"]["maximum"] == 100
        assert "signed" in params["cursor"]["description"]
    media_post = value["paths"]["/api/v1/training-records/{record_id}/media"]["post"]
    assert set(media_post["responses"]) == {"201", "400", "401", "403", "404", "409", "413", "415", "500", "503"}
    request = media_post["requestBody"]["content"]["multipart/form-data"]["schema"]
    request = components[request["$ref"].rsplit("/", 1)[-1]]
    assert set(request["properties"]) == {"file"}
    delete = value["paths"]["/api/v1/training-records/{record_id}/media/{media_id}"]["delete"]
    assert "503" in delete["responses"] and "204" in delete["responses"]
    for operation in (media_post, delete):
        response = resolve(value, operation["responses"]["503"]["content"]["application/json"]["schema"])
        body = resolve(value, response["properties"]["error"])
        code = resolve(value, body["properties"]["code"])
        assert set(code["enum"]) == {"media_persistence_unavailable", "media_storage_unavailable"}
    too_large = resolve(value, media_post["responses"]["413"]["content"]["application/json"]["schema"])
    too_large_code = resolve(value, resolve(value, too_large["properties"]["error"])["properties"]["code"])
    assert too_large_code["enum"] == ["media_file_too_large"]
    assert set(components["TrainingMedia"]["properties"]) >= {"access_url", "expires_at"}
    assert "storage_key" not in components["TrainingMedia"]["properties"]


def test_every_operation_has_exact_status_request_and_success_contract():
    value = schema(); components = value["components"]["schemas"]
    assert set(STATUS_CODES) == {(path, method) for path, methods in OPERATIONS.items() for method in methods}
    for key, expected in STATUS_CODES.items():
        operation = value["paths"][key[0]][key[1]]
        assert {int(code) for code in operation["responses"]} == expected
        if key in REQUESTS:
            content = operation["requestBody"]["content"]
            media_type = "multipart/form-data" if key == ("/api/v1/training-records/{record_id}/media", "post") else "application/json"
            request = resolve(value, content[media_type]["schema"])
            fields, required = REQUESTS[key]
            assert set(request["properties"]) == fields
            assert set(request.get("required", [])) == required
            assert request["additionalProperties"] is False
        else:
            assert "requestBody" not in operation
    assert set(SUCCESS_COMPONENT) == {key for key, statuses in STATUS_CODES.items() if 200 in statuses or 201 in statuses}
    for key, (status, component_name) in SUCCESS_COMPONENT.items():
        response_schema = value["paths"][key[0]][key[1]]["responses"][str(status)]["content"]["application/json"]["schema"]
        assert response_schema["$ref"].endswith("/" + component_name)
        assert components[component_name]["additionalProperties"] is False
    for name in ("CourseListEnvelope", "TrainingPlanListEnvelope", "TrainingRecordListEnvelope", "TrainingMediaListEnvelope"):
        envelope = components[name]
        assert set(envelope["properties"]) == {"data", "meta", "links"}
        assert set(envelope["required"]) == {"data", "meta", "links"}
        meta = resolve(value, envelope["properties"]["meta"])
        links = resolve(value, envelope["properties"]["links"])
        assert set(meta["properties"]) == set(meta["required"]) == {"page_size"}
        assert set(links["properties"]) == set(links["required"]) == {"next"}
        assert meta["additionalProperties"] is links["additionalProperties"] is False


def test_every_operation_freezes_role_scope_hiding_and_decision_order():
    value = schema()
    assert set(AUTHORIZATION) == {(path, method) for path, methods in OPERATIONS.items() for method in methods}
    for key, contract in AUTHORIZATION.items():
        roles, scope, hides_parent, action, state_conflicts, *ordering = contract
        action_before_parent = ordering == [True]
        expected = {
            "roles": list(roles),
            "scope": scope,
            "decision_order": ["401_authentication_required"],
        }
        if action_before_parent and action is not None:
            expected["decision_order"].append("403_action_not_permitted")
            expected["action"] = action
        if hides_parent:
            expected["decision_order"].append("404_parent_or_resource_out_of_scope")
            expected["out_of_scope"] = (
                "404_not_found_after_action_permission" if action_before_parent
                else "404_not_found_before_action_permission"
            )
        if not action_before_parent and action is not None:
            expected["decision_order"].append("403_action_not_permitted")
            expected["action"] = action
        if state_conflicts:
            expected["decision_order"].append("409_business_state_conflict")
        assert value["paths"][key[0]][key[1]]["x-authorization"] == expected


def test_schema_is_not_an_http_resource():
    paths = set(schema()["paths"])
    assert not any("schema" in path.lower() or "docs" in path.lower() for path in paths)
