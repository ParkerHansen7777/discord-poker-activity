
from poker_bot.persistence.database import Database
from poker_bot.dependencies import ServiceContainer, build_services

from poker_bot.application.services.registration_service import RegistrationService
from poker_bot.application.services.banking_service import BankingService
from poker_bot.application.services.loan_service import LoanService
from poker_bot.application.services.transaction_service import TransactionService
from poker_bot.application.services.admin_service import AdminService


def test_build_services_returns_service_container(tmp_path):
    database = Database(tmp_path / "test.db")

    services = build_services(database)

    assert isinstance(services, ServiceContainer)


def test_build_services_creates_all_services(tmp_path):
    database = Database(tmp_path / "test.db")

    services = build_services(database)

    assert isinstance(services.registration_service, RegistrationService)
    assert isinstance(services.banking_service, BankingService)
    assert isinstance(services.loan_service, LoanService)
    assert isinstance(services.transaction_service, TransactionService)
    assert isinstance(services.admin_service, AdminService)


def test_services_share_the_same_database_instance(tmp_path):
    database = Database(tmp_path / "test.db")

    services = build_services(database)

    assert services.registration_service.database is database
    assert services.banking_service.database is database
    assert services.loan_service.database is database
    assert services.admin_service.database is database


def test_services_share_repository_instances(tmp_path):
    database = Database(tmp_path / "test.db")

    services = build_services(database)

    registration = services.registration_service
    banking = services.banking_service
    loan = services.loan_service
    transactions = services.transaction_service
    admin = services.admin_service

    # PlayerRepository is shared across all five services.
    assert registration.player_repository is banking.player_repository
    assert banking.player_repository is loan.player_repository
    assert loan.player_repository is transactions.player_repository
    assert transactions.player_repository is admin.player_repository

    # ServerRepository is shared across the services that use it.
    assert registration.server_repository is loan.server_repository
    assert loan.server_repository is transactions.server_repository
    assert transactions.server_repository is admin.server_repository

    # TransactionRepository is shared across all services that use it.
    assert registration.transaction_repository is banking.transaction_repository
    assert banking.transaction_repository is loan.transaction_repository
    assert loan.transaction_repository is transactions.transaction_repository
    assert transactions.transaction_repository is admin.transaction_repository

    # LoanRepository is shared between LoanService and AdminService.
    assert loan.loan_repository is admin.loan_repository
