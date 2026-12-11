# Copyright 2026 Canonical Ltd.
# See LICENSE file for licensing details.
#
# To learn more about testing, see https://documentation.ubuntu.com/ops/latest/explanation/testing/

import dataclasses
import unittest.mock

import ops
import pytest
from conftest import (
    GIT_RELATION_ENDPOINT,
)

import constants


def test_non_leader_unit(context, state_with_credentials):
    """Test no-op of non leader unit."""
    state = dataclasses.replace(state_with_credentials, leader=False)

    unit_status_before = state.unit_status

    state_out = context.run(context.on.start(), state)

    assert state_out.unit_status == unit_status_before


def test_missing_git_relation(context, state_with_credentials):
    """Test to ensure errorless execution when git relation is missing."""
    state = dataclasses.replace(state_with_credentials, relations=[])

    state_out = context.run(context.on.config_changed(), state)

    assert state_out.unit_status == ops.ActiveStatus()


def test_missing_repository_url_config(context, state_with_credentials):
    """Test missing repository url config."""
    config = state_with_credentials.config.copy()
    config.pop(constants.REPOSITORY_URL_CONFIG)

    state = dataclasses.replace(state_with_credentials, config=config)

    state_out = context.run(context.on.config_changed(), state)

    assert state_out.unit_status == ops.BlockedStatus(constants.MISSING_REPOSITORY_URL_MESSAGE)
    assert state_out.get_relations(GIT_RELATION_ENDPOINT)[0].local_app_data == {}


def test_invalid_authentication_method(context, state_with_credentials):
    """Test invalid value for authentication_method config."""
    config = state_with_credentials.config.copy()
    config[constants.AUTHENTICATION_METHOD_CONFIG] = "invalid"

    state = dataclasses.replace(state_with_credentials, config=config)

    state_out = context.run(context.on.config_changed(), state)

    assert state_out.unit_status == ops.BlockedStatus(constants.INVALID_AUTHENTICATION_MESSAGE)


def test_missing_username(context, state_with_credentials):
    """Test missing username config."""
    config = state_with_credentials.config.copy()
    config.pop(constants.CREDENTIALS_USERNAME_CONFIG)

    state = dataclasses.replace(state_with_credentials, config=config)

    state_out = context.run(context.on.config_changed(), state)

    assert state_out.unit_status == ops.BlockedStatus(constants.MISSING_USERNAME_MESSAGE)
    assert state_out.get_relations(GIT_RELATION_ENDPOINT)[0].local_app_data == {}


def test_missing_personal_access_token_secret_config(context, state_with_credentials):
    """Test missing personal access token secret config."""
    config = state_with_credentials.config.copy()
    config.pop(constants.CREDENTIALS_PERSONAL_ACCESS_TOKEN_SECRET_CONFIG)

    state = dataclasses.replace(state_with_credentials, config=config)

    state_out = context.run(context.on.config_changed(), state)

    assert state_out.unit_status == ops.BlockedStatus(
        constants.MISSING_PERSONAL_ACCESS_TOKEN_SECRET_MESSAGE
    )
    assert state_out.get_relations(GIT_RELATION_ENDPOINT)[0].local_app_data == {}


@pytest.mark.parametrize("exception", [ops.SecretNotFoundError, ops.ModelError])
def test_invalid_personal_access_token_secret(context, state_with_credentials, exception):
    """Test error while accessing the personal access token secret."""
    with unittest.mock.patch("ops.Model.get_secret", side_effect=exception):
        state_out = context.run(context.on.config_changed(), state_with_credentials)

        assert state_out.unit_status == ops.BlockedStatus(
            constants.INVALID_PERSONAL_ACCESS_TOKEN_SECRET_MESSAGE
        )
        assert state_out.get_relations(GIT_RELATION_ENDPOINT)[0].local_app_data == {}


def test_missing_personal_access_token_in_secret(context, state_with_credentials):
    """Test for missing personal access token in provided secret."""
    empty_secret = ops.testing.Secret({})
    config = state_with_credentials.config.copy()
    config[constants.CREDENTIALS_PERSONAL_ACCESS_TOKEN_SECRET_CONFIG] = empty_secret.id

    state = dataclasses.replace(state_with_credentials, secrets=[empty_secret], config=config)

    state_out = context.run(context.on.config_changed(), state)

    assert state_out.unit_status == ops.BlockedStatus(
        constants.MISSING_PERSONAL_ACCESS_TOKEN_IN_SECRET_MESSAGE
    )
    assert state_out.get_relations(GIT_RELATION_ENDPOINT)[0].local_app_data == {}


def test_missing_ssh_private_key_secret_config(context, state_with_ssh):
    """Test missing SSH private key secret config."""
    config = state_with_ssh.config.copy()
    config.pop(constants.SSH_PRIVATE_KEY_SECRET_CONFIG)

    state = dataclasses.replace(state_with_ssh, config=config)

    state_out = context.run(context.on.config_changed(), state)

    assert state_out.unit_status == ops.BlockedStatus(
        constants.MISSING_SSH_PRIVATE_KEY_SECRET_MESSAGE
    )
    assert state_out.get_relations(GIT_RELATION_ENDPOINT)[0].local_app_data == {}


@pytest.mark.parametrize("exception", [ops.SecretNotFoundError, ops.ModelError])
def test_invalid_ssh_private_key_secret(context, state_with_ssh, exception):
    """Test error while accessing the ssh private key secret."""
    with unittest.mock.patch("ops.Model.get_secret", side_effect=exception):
        state_out = context.run(context.on.config_changed(), state_with_ssh)

        assert state_out.unit_status == ops.BlockedStatus(
            constants.INVALID_SSH_PRIVATE_KEY_MESSAGE
        )
        assert state_out.get_relations(GIT_RELATION_ENDPOINT)[0].local_app_data == {}


def test_missing_ssh_private_key_in_secret(context, state_with_ssh):
    """Test for missing personal access token in provided secret."""
    empty_secret = ops.testing.Secret({})
    config = state_with_ssh.config.copy()
    config[constants.SSH_PRIVATE_KEY_SECRET_CONFIG] = empty_secret.id

    state = dataclasses.replace(state_with_ssh, secrets=[empty_secret], config=config)

    state_out = context.run(context.on.config_changed(), state)

    assert state_out.unit_status == ops.BlockedStatus(
        constants.MISSING_SSH_PRIVATE_KEY_IN_SECRET_MESSAGE
    )
    assert state_out.get_relations(GIT_RELATION_ENDPOINT)[0].local_app_data == {}


def test_credentials(context, state_with_credentials, credentials_data):
    """Test setting valid config for credentials."""
    state_out = context.run(context.on.config_changed(), state_with_credentials)

    credentials_data.pop("secret-credentials-personal-access-token")

    assert state_out.unit_status == ops.ActiveStatus()
    assert {
        key: value
        for key, value in state_out.get_relations(GIT_RELATION_ENDPOINT)[0].local_app_data.items()
        if key != "secret-credentials-personal-access-token"
    } == credentials_data

    updated_config = state_out.config.copy()
    updated_config[constants.REPOSITORY_URL_CONFIG] = "another-url"

    state_with_updated_config = dataclasses.replace(state_out, config=updated_config)

    state_out = context.run(context.on.config_changed(), state_with_updated_config)

    assert state_out.unit_status == ops.ActiveStatus()
    assert (
        state_out.get_relations(GIT_RELATION_ENDPOINT)[0].local_app_data["repository-url"]
        == "another-url"
    )


def test_ssh(context, state_with_ssh, ssh_data):
    """Test setting valid config for ssh."""
    state_out = context.run(context.on.config_changed(), state_with_ssh)

    ssh_data.pop("secret-ssh-private-key")

    assert state_out.unit_status == ops.ActiveStatus()
    assert {
        key: value
        for key, value in state_out.get_relations(GIT_RELATION_ENDPOINT)[0].local_app_data.items()
        if key != "secret-ssh-private-key"
    } == ssh_data

    updated_config = {
        **state_out.config,
        constants.PATH_CONFIG: "new/path",
        constants.TRACKING_REF_CONFIG: "new/branch",
        constants.SSH_STRICT_HOST_KEY_CHECKING_CONFIG: False,
    }

    state_with_updated_config = dataclasses.replace(state_out, config=updated_config)

    state_out = context.run(context.on.config_changed(), state_with_updated_config)

    assert state_out.unit_status == ops.ActiveStatus()

    relation_data = state_out.get_relations(GIT_RELATION_ENDPOINT)[0].local_app_data
    assert relation_data["path"] == "new/path"
    assert relation_data["tracking-ref"] == "new/branch"
    assert relation_data["ssh-strict-host-key-checking"] == "false"


def _relation_secret_content(state, field):
    """Return the content of the relation secret referenced by `field` in the git databag."""
    secret_id = state.get_relations(GIT_RELATION_ENDPOINT)[0].local_app_data[field]
    return state.get_secret(id=secret_id).latest_content


@pytest.mark.parametrize(
    "state_fixture, secret_fixture, secret_key, relation_secret_field",
    [
        (
            "state_with_ssh_passphrase_and_port",
            "ssh_private_key_secret",
            constants.SSH_PRIVATE_KEY,
            "secret-ssh-private-key",
        ),
        (
            "state_with_ssh_passphrase_and_port",
            "ssh_passphrase_secret",
            constants.SSH_PASSPHRASE,
            "secret-ssh-passphrase",
        ),
        (
            "state_with_credentials",
            "personal_access_token_secret",
            constants.PERSONAL_ACCESS_TOKEN,
            "secret-credentials-personal-access-token",
        ),
    ],
)
def test_user_secret_rotation_is_propagated(
    request, context, state_fixture, secret_fixture, secret_key, relation_secret_field
):
    """Test that a new revision of a user secret is republished on the git relation."""
    state = request.getfixturevalue(state_fixture)
    user_secret = request.getfixturevalue(secret_fixture)

    state_out = context.run(context.on.config_changed(), state)
    assert state_out.unit_status == ops.ActiveStatus()

    rotated_secret = dataclasses.replace(
        user_secret,
        tracked_content=user_secret.latest_content,
        latest_content={secret_key: "rotated-value"},
    )
    state_rotated = dataclasses.replace(
        state_out,
        secrets=[
            rotated_secret if secret.id == user_secret.id else secret
            for secret in state_out.secrets
        ],
    )

    state_out = context.run(context.on.secret_changed(rotated_secret), state_rotated)

    assert state_out.unit_status == ops.ActiveStatus()
    assert "rotated-value" in _relation_secret_content(state_out, relation_secret_field).values()
    assert state_out.get_secret(id=user_secret.id).tracked_content == {secret_key: "rotated-value"}


@pytest.mark.parametrize("exception", [ops.SecretNotFoundError, ops.ModelError])
def test_invalid_ssh_passphrase_secret(context, state_with_ssh_passphrase_and_port, exception):
    """Test error while accessing the ssh passphrase secret."""
    original_get_secret = ops.Model.get_secret

    def _get_secret_side_effect(self_model, *args, **kwargs):
        if kwargs.get("label") == constants.SSH_PASSPHRASE:
            raise exception
        return original_get_secret(self_model, *args, **kwargs)

    with unittest.mock.patch.object(
        ops.Model, "get_secret", autospec=True, side_effect=_get_secret_side_effect
    ):
        state_out = context.run(context.on.config_changed(), state_with_ssh_passphrase_and_port)

    assert state_out.unit_status == ops.BlockedStatus(
        constants.INVALID_SSH_PASSPHRASE_SECRET_MESSAGE
    )
    assert state_out.get_relations(GIT_RELATION_ENDPOINT)[0].local_app_data == {}


def test_missing_ssh_passphrase_in_secret(
    context, state_with_ssh_passphrase_and_port, ssh_private_key_secret
):
    """Test for missing ssh passphrase in provided secret."""
    empty_secret = ops.testing.Secret({})
    config = state_with_ssh_passphrase_and_port.config.copy()
    config[constants.SSH_PASSPHRASE_SECRET_CONFIG] = empty_secret.id

    state = dataclasses.replace(
        state_with_ssh_passphrase_and_port,
        secrets=[ssh_private_key_secret, empty_secret],
        config=config,
    )

    state_out = context.run(context.on.config_changed(), state)

    assert state_out.unit_status == ops.BlockedStatus(
        constants.MISSING_SSH_PASSPHRASE_IN_SECRET_MESSAGE
    )
    assert state_out.get_relations(GIT_RELATION_ENDPOINT)[0].local_app_data == {}


def test_ssh_with_passphrase_and_port(
    context, state_with_ssh_passphrase_and_port, ssh_data_with_passphrase_and_port
):
    """Test setting valid config for ssh with passphrase and port."""
    state_out = context.run(context.on.config_changed(), state_with_ssh_passphrase_and_port)

    ssh_data_with_passphrase_and_port.pop("secret-ssh-private-key")
    ssh_data_with_passphrase_and_port.pop("secret-ssh-passphrase")

    assert state_out.unit_status == ops.ActiveStatus()
    assert {
        key: value
        for key, value in state_out.get_relations(GIT_RELATION_ENDPOINT)[0].local_app_data.items()
        if key not in ("secret-ssh-private-key", "secret-ssh-passphrase")
    } == ssh_data_with_passphrase_and_port
