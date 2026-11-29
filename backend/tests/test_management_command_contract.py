from django.core.management import get_commands


def test_no_fixed_credential_admin_bootstrap_command():
    commands = get_commands()

    assert "create_test_user" not in commands
    assert "createsuperuser" in commands
