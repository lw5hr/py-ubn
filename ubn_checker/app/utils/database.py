#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Database Utilities

This module provides database integration using SQLAlchemy.
It defines the database models and provides functions for database operations.

Author: LW5HR
"""

import os
from typing import List, Dict, Optional
from datetime import date, time

from sqlalchemy import create_engine, Column, Integer, String, Float, Date, Time, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship, Session

# Create the base class for declarative models
Base = declarative_base()

# Define the database models
class QsoModel(Base):
    """
    SQLAlchemy model for QSO data.
    """
    __tablename__ = 'qsos'
    
    id = Column(Integer, primary_key=True)
    call = Column(String, nullable=False)
    date_str = Column(String, nullable=False)  # Store as string for easier serialization
    time_str = Column(String, nullable=False)  # Store as string for easier serialization
    band = Column(String, nullable=False)
    mode = Column(String, nullable=False)
    operator = Column(String, nullable=False)
    exchange_tx = Column(String)
    exchange_rx = Column(String)
    frequency = Column(String)
    rst_received = Column(String)
    rst_sent = Column(String)
    cq_zone = Column(String)
    itu_zone = Column(String)
    state = Column(String)
    qth_locator = Column(String)
    contest_id = Column(String)
    
    # Relationships
    worked_also_associations = relationship(
        'WorkedAlsoModel',
        primaryjoin='or_(QsoModel.id==WorkedAlsoModel.qso_id, QsoModel.id==WorkedAlsoModel.worked_also_id)',
        cascade='all, delete-orphan'
    )
    
class WorkedAlsoModel(Base):
    """
    SQLAlchemy model for the worked_also relationship between QSOs.
    """
    __tablename__ = 'worked_also'
    
    id = Column(Integer, primary_key=True)
    qso_id = Column(Integer, ForeignKey('qsos.id'), nullable=False)
    worked_also_id = Column(Integer, ForeignKey('qsos.id'), nullable=False)
    
class OperatorErrorStatsModel(Base):
    """
    SQLAlchemy model for operator error statistics.
    """
    __tablename__ = 'operator_error_stats'
    
    id = Column(Integer, primary_key=True)
    operator = Column(String, nullable=False, unique=True)
    nil_errors = Column(Integer, default=0)
    bad_exchange_errors = Column(Integer, default=0)
    unique_errors = Column(Integer, default=0)
    total_errors = Column(Integer, default=0)
    total_qsos = Column(Integer, default=0)
    error_percentage = Column(Float, default=0.0)
    
# Database connection and session management
class Database:
    """
    Database connection and session management.
    """
    
    def __init__(self, db_path: Optional[str] = None):
        """
        Initialize the database connection.
        
        Args:
            db_path: Path to the SQLite database file. If None, an in-memory database is used.
        """
        if db_path:
            self.engine = create_engine(f'sqlite:///{db_path}')
        else:
            self.engine = create_engine('sqlite:///:memory:')
            
        # Create tables if they don't exist
        Base.metadata.create_all(self.engine)
        
        # Create a session factory
        self.Session = sessionmaker(bind=self.engine)
        
    def get_session(self) -> Session:
        """
        Get a new database session.
        
        Returns:
            A new SQLAlchemy session
        """
        return self.Session()
        
    def close(self):
        """
        Close the database connection.
        """
        self.engine.dispose()
        
# Conversion functions between domain models and database models
def qso_to_model(qso, session: Session) -> QsoModel:
    """
    Convert a Qso domain model to a QsoModel database model.
    
    Args:
        qso: The Qso domain model to convert
        session: The database session
        
    Returns:
        A QsoModel database model
    """
    from ..models.qso import Qso
    
    model = QsoModel(
        call=qso.call,
        date_str=qso.date.isoformat(),
        time_str=qso.time.isoformat(),
        band=qso.band,
        mode=qso.mode,
        operator=qso.operator,
        exchange_tx=qso.exchange_tx,
        exchange_rx=qso.exchange_rx,
        frequency=qso.frequency,
        rst_received=qso.rst_received,
        rst_sent=qso.rst_sent,
        cq_zone=qso.cq_zone,
        itu_zone=qso.itu_zone,
        state=qso.state,
        qth_locator=qso.qth_locator,
        contest_id=qso.contest_id
    )
    
    session.add(model)
    session.flush()  # Flush to get the ID
    
    # Add worked_also relationships
    for worked_also_qso in qso.worked_also:
        worked_also_model = qso_to_model(worked_also_qso, session)
        association = WorkedAlsoModel(qso_id=model.id, worked_also_id=worked_also_model.id)
        session.add(association)
        
    return model
    
def model_to_qso(model: QsoModel, session: Session):
    """
    Convert a QsoModel database model to a Qso domain model.
    
    Args:
        model: The QsoModel database model to convert
        session: The database session
        
    Returns:
        A Qso domain model
    """
    from ..models.qso import Qso
    
    # Parse date and time from strings
    qso_date = date.fromisoformat(model.date_str)
    qso_time = time.fromisoformat(model.time_str)
    
    qso = Qso(
        call=model.call,
        date=qso_date,
        time=qso_time,
        band=model.band,
        mode=model.mode,
        operator=model.operator,
        exchange_tx=model.exchange_tx,
        exchange_rx=model.exchange_rx,
        frequency=model.frequency,
        rst_received=model.rst_received,
        rst_sent=model.rst_sent,
        cq_zone=model.cq_zone,
        itu_zone=model.itu_zone,
        state=model.state,
        qth_locator=model.qth_locator,
        contest_id=model.contest_id
    )
    
    # Add worked_also relationships
    for association in model.worked_also_associations:
        if association.qso_id == model.id:
            worked_also_model = session.query(QsoModel).get(association.worked_also_id)
        else:
            worked_also_model = session.query(QsoModel).get(association.qso_id)
            
        if worked_also_model:
            worked_also_qso = model_to_qso(worked_also_model, session)
            qso.add_worked_also(worked_also_qso)
            
    return qso
    
def operator_error_stats_to_model(stats, session: Session) -> OperatorErrorStatsModel:
    """
    Convert an OperatorErrorStats domain model to an OperatorErrorStatsModel database model.
    
    Args:
        stats: The OperatorErrorStats domain model to convert
        session: The database session
        
    Returns:
        An OperatorErrorStatsModel database model
    """
    from ..models.operator_error_stats import OperatorErrorStats
    
    model = OperatorErrorStatsModel(
        operator=stats.operator,
        nil_errors=stats.nil_errors,
        bad_exchange_errors=stats.bad_exchange_errors,
        unique_errors=stats.unique_errors,
        total_errors=stats.total_errors,
        total_qsos=stats.total_qsos,
        error_percentage=stats.error_percentage
    )
    
    session.add(model)
    return model
    
def model_to_operator_error_stats(model: OperatorErrorStatsModel):
    """
    Convert an OperatorErrorStatsModel database model to an OperatorErrorStats domain model.
    
    Args:
        model: The OperatorErrorStatsModel database model to convert
        
    Returns:
        An OperatorErrorStats domain model
    """
    from ..models.operator_error_stats import OperatorErrorStats
    
    return OperatorErrorStats(
        operator=model.operator,
        nil_errors=model.nil_errors,
        bad_exchange_errors=model.bad_exchange_errors,
        unique_errors=model.unique_errors,
        total_errors=model.total_errors,
        total_qsos=model.total_qsos,
        error_percentage=model.error_percentage
    )
