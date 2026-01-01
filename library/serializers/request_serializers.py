from rest_framework import serializers
from library.models import Request, Vote, Reader


class RequestSerializer(serializers.ModelSerializer):
    total_votes = serializers.IntegerField(read_only=True)

    class Meta:
        model = Request
        fields = [
            "id",
            "title",
            "reader",
            "isbn10",
            "isbn13",
            "description",
            "status",
            "total_votes",
        ]
        read_only_fields = ["reader", "status"]

    def validate(self, data):
        if not data.get("isbn13") and not data.get("isbn10"):
            raise serializers.ValidationError(
                {"detail": "you need to provide isnb13 or isbn10"},
            )

        return data

    def create(self, validated_data):
        user = self.context["user"]

        reader = Reader.objects.filter(user=user).first()

        return Request.objects.create(reader=reader, **validated_data)


class RequestUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Request
        fields = ["id", "title", "isbn10", "isbn13", "description"]

    def validate(self, data):
        if not data.get("isbn13") and not data.get("isbn10"):
            raise serializers.ValidationError(
                {"detail": "you need to provide isnb13 or isbn10"},
            )

        if self.instance.status != Request.RequestStatus.PENDING:
            raise serializers.ValidationError(
                {"detail": "Only pending requests can be updated"},
            )

        return data


class RequestUpdateStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Request
        fields = ["id", "status"]

    def validate(self, data):
        if self.instance.status != Request.RequestStatus.PENDING:
            raise serializers.ValidationError(
                {"detail": "Only pending requests can be changed"},
            )

        return data


class RequestVoteSerializer(serializers.Serializer):
    def validate(self, data):
        if self.instance.status != Request.RequestStatus.PENDING:
            raise serializers.ValidationError(
                {"detail": "Only pending requests can be voted for"},
            )

        return data

    def save(self, **kwargs):
        request = self.instance
        user = self.context["user"]

        reader = Reader.objects.filter(user=user).first()

        Vote.objects.get_or_create(request=request, reader=reader)
