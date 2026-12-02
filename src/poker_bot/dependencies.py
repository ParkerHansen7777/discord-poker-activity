from dataclasses import dataclass
from poker_bot.persistence.database import Database
from poker_bot.persistence.repositories.player_repository import PlayerRepository
from poker_bot.persistence.repositories.server_repository import ServerRepository
from poker_bot.persistence.repositories.transaction_repository import TransactionRepository
from poker_bot.persistence.repositories.loan_repository import LoanRepository
from poker_bot.application.services.registration_service import RegistrationService
from poker_bot.application.services.banking_service import BankingService
from poker_bot.application.services.loan_service import LoanService
from poker_bot.application.services.transaction_service import TransactionService
from poker_bot.application.services.admin_service import AdminService

@dataclass
class ServiceContainer:
    registration_service: RegistrationService
    banking_service: BankingService
    loan_service: LoanService
    transaction_service: TransactionService
    admin_service: AdminService

def build_services(database: Database) -> ServiceContainer:

    player_repository = PlayerRepository(database)
    server_repository = ServerRepository(database)
    transaction_repository = TransactionRepository(database)
    loan_repository = LoanRepository(database)

    registration_service = RegistrationService(database, player_repository, server_repository, transaction_repository)
    banking_service = BankingService(database, player_repository, transaction_repository)
    loan_service = LoanService(database, player_repository, server_repository, loan_repository, transaction_repository)
    transaction_service = TransactionService(player_repository, server_repository, transaction_repository)
    admin_service = AdminService(database, player_repository, server_repository, transaction_repository, loan_repository)

    return ServiceContainer(registration_service, banking_service, loan_service, transaction_service, admin_service)
