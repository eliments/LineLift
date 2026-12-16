from src.data.database import get_database_connection
from src.services.encryption import get_user_contact, mask_contact


class AccountsViewModel:
    """Handles account information and confidential contact details."""

    def get_contact(self, user_id, actor_id):
        db = get_database_connection()

        try:
            contact = get_user_contact(
                db,
                actor_id,
                user_id)

            if contact is None:
                return None

            return mask_contact(contact)

        finally:
            db.close()
