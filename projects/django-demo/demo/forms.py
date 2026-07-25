import uuid

from django import forms


class CheckoutForm(forms.Form):
    email = forms.EmailField(
        initial="demo-user@example.test",
        widget=forms.EmailInput(attrs={"autocomplete": "email"}),
    )
    delivery_name = forms.CharField(
        max_length=120,
        initial="Anmol Demo",
        widget=forms.TextInput(attrs={"autocomplete": "name"}),
    )
    idempotency_key = forms.CharField(widget=forms.HiddenInput)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.is_bound:
            self.initial["idempotency_key"] = str(uuid.uuid4())


class OperatorKeyForm(forms.Form):
    operator_key = forms.CharField(
        label="Operator key",
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )
