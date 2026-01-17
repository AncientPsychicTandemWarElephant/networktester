"""
WinTestLab v7.0 - Authentication Service
Simple authentication service for desktop application
"""

import logging
from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import HTTPException, status

from ..database.models import User, UserRole
from ..database import DatabaseManager

logger = logging.getLogger(__name__)

# Simple secret key for desktop application
# In production, this would be loaded from secure configuration
SECRET_KEY = "wintestlab_v7_desktop_secret_key_change_in_production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 1440  # 24 hours for desktop convenience

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class AuthService:
    """Authentication service for desktop application"""
    
    def __init__(self, db: DatabaseManager):
        self.db = db
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash"""
        try:
            return pwd_context.verify(plain_password, hashed_password)
        except Exception as e:
            logger.error(f"Password verification error: {e}")
            return False
    
    def get_password_hash(self, password: str) -> str:
        """Hash a password"""
        return pwd_context.hash(password)
    
    async def authenticate_user(self, username: str, password: str) -> Optional[User]:
        """Authenticate user with username and password"""
        try:
            # Get user from database
            user = await self.db.get_user(username=username)
            if not user:
                logger.warning(f"Authentication failed: user '{username}' not found")
                return None
            
            # Check if user is active
            if not user.is_active:
                logger.warning(f"Authentication failed: user '{username}' is inactive")
                return None
            
            # Verify password
            if not user.password_hash:
                logger.warning(f"Authentication failed: user '{username}' has no password")
                return None
            
            if not self.verify_password(password, user.password_hash):
                logger.warning(f"Authentication failed: invalid password for user '{username}'")
                return None
            
            logger.info(f"User '{username}' authenticated successfully")
            return user
            
        except Exception as e:
            logger.error(f"Authentication error for user '{username}': {e}")
            return None
    
    async def create_access_token(self, user: User) -> dict:
        """Create access token for authenticated user"""
        try:
            expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
            
            to_encode = {
                "sub": str(user.id),
                "username": user.username,
                "role": user.role.value,
                "exp": expire,
                "iat": datetime.utcnow(),
                "desktop_app": True  # Flag to identify desktop tokens
            }
            
            encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
            
            return {
                "access_token": encoded_jwt,
                "token_type": "bearer",
                "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60,
                "expires_at": expire.isoformat()
            }
            
        except Exception as e:
            logger.error(f"Token creation error: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Could not create access token"
            )
    
    async def verify_token(self, token: str) -> Optional[dict]:
        """Verify and decode access token"""
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            
            # Check if token is for desktop app
            if not payload.get("desktop_app"):
                logger.warning("Token not valid for desktop application")
                return None
            
            # Extract user information
            user_id = payload.get("sub")
            username = payload.get("username")
            
            if not user_id or not username:
                logger.warning("Invalid token payload")
                return None
            
            return {
                "user_id": int(user_id),
                "username": username,
                "role": payload.get("role", "user"),
                "exp": payload.get("exp")
            }
            
        except JWTError as e:
            logger.warning(f"JWT verification failed: {e}")
            return None
        except Exception as e:
            logger.error(f"Token verification error: {e}")
            return None
    
    async def create_default_user(self) -> User:
        """Create default admin user for desktop application"""
        try:
            # Check if default user already exists
            existing_user = await self.db.get_user(username="admin")
            if existing_user:
                return existing_user
            
            # Create default admin user
            default_user = User(
                username="admin",
                email="admin@localhost",
                full_name="Administrator",
                password_hash=self.get_password_hash("admin"),  # Default password
                role=UserRole.ADMIN,
                is_active=True,
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            
            created_user = await self.db.create_user(default_user)
            if created_user:
                logger.info("Default admin user created successfully")
                logger.warning("SECURITY: Default admin user created with password 'admin'. Please change this password!")
                return created_user
            else:
                raise Exception("Failed to create default user")
            
        except Exception as e:
            logger.error(f"Create default user error: {e}")
            raise
    
    async def change_password(self, user_id: int, old_password: str, new_password: str) -> bool:
        """Change user password"""
        try:
            # Get user
            user = await self.db.get_user(user_id=user_id)
            if not user:
                return False
            
            # Verify old password
            if not self.verify_password(old_password, user.password_hash):
                logger.warning(f"Password change failed: incorrect old password for user {user.username}")
                return False
            
            # Update password
            user.password_hash = self.get_password_hash(new_password)
            user.updated_at = datetime.now()
            
            updated_user = await self.db.update_user(user)
            if updated_user:
                logger.info(f"Password changed successfully for user {user.username}")
                return True
            else:
                return False
            
        except Exception as e:
            logger.error(f"Change password error: {e}")
            return False

# Dependency function to get current user from token
async def get_current_user(token: str, auth_service: AuthService) -> User:
    """Get current user from JWT token"""
    
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        # Verify token
        token_data = await auth_service.verify_token(token)
        if not token_data:
            raise credentials_exception
        
        # Get user from database
        user = await auth_service.db.get_user(user_id=token_data["user_id"])
        if not user:
            raise credentials_exception
        
        # Check if user is still active
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User account is inactive"
            )
        
        return user
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get current user error: {e}")
        raise credentials_exception