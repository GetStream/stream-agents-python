import pytest
from stream_agents.core.phone import Voicemail


class TestVoicemail:
    # The router refuses a bad message only when it creates the session, which is after
    # the phone rings.
    @pytest.mark.parametrize(
        "message", ["", "   ", "a" * 1001], ids=["empty", "spaces", "too long"]
    )
    def test_a_message_the_router_refuses_is_refused_before_the_call(
        self, message: str
    ):
        with pytest.raises(ValueError, match="1 to 1000 characters"):
            Voicemail.leave_message(message)

    def test_a_message_of_1000_characters_is_accepted(self):
        voicemail = Voicemail.leave_message("a" * 1000)

        assert voicemail.message == "a" * 1000
