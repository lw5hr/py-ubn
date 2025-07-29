#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Debug Configuration Profiles for UBN Checker

This file provides pre-configured debug profiles for different development stages.
Use these profiles to quickly switch between different debugging levels.
"""

import os
from debug_config import DebugConfig, configure_debug

class DebugProfiles:
    """Pre-defined debug configuration profiles"""
    
    @staticmethod
    def development():
        """Full debugging for development"""
        configure_debug(
            log_level=DebugConfig.TRACE,
            console_level=DebugConfig.DEBUG,
            file_level=DebugConfig.TRACE,
            verbose_mode=True,
            performance_mode=True,
            ui_debug_mode=True,
            file_debug_mode=True
        )
        print("🔧 Development debug profile activated")
        print("   - Full logging enabled")
        print("   - Performance monitoring enabled")
        print("   - UI event debugging enabled")
        print("   - File operation debugging enabled")
    
    @staticmethod
    def testing():
        """Moderate debugging for testing"""
        configure_debug(
            log_level=DebugConfig.DEBUG,
            console_level=DebugConfig.INFO,
            file_level=DebugConfig.DEBUG,
            verbose_mode=False,
            performance_mode=True,
            ui_debug_mode=False,
            file_debug_mode=True
        )
        print("🧪 Testing debug profile activated")
        print("   - Standard logging enabled")
        print("   - Performance monitoring enabled")
        print("   - File operation debugging enabled")
    
    @staticmethod
    def production():
        """Minimal debugging for production"""
        configure_debug(
            log_level=DebugConfig.INFO,
            console_level=DebugConfig.WARNING,
            file_level=DebugConfig.INFO,
            verbose_mode=False,
            performance_mode=False,
            ui_debug_mode=False,
            file_debug_mode=False
        )
        print("🚀 Production debug profile activated")
        print("   - Minimal logging enabled")
        print("   - Only warnings and errors to console")
    
    @staticmethod
    def performance():
        """Performance-focused debugging"""
        configure_debug(
            log_level=DebugConfig.INFO,
            console_level=DebugConfig.WARNING,
            file_level=DebugConfig.DEBUG,
            verbose_mode=False,
            performance_mode=True,
            ui_debug_mode=False,
            file_debug_mode=False
        )
        print("⚡ Performance debug profile activated")
        print("   - Performance monitoring enabled")
        print("   - Standard file logging")
    
    @staticmethod
    def troubleshooting():
        """Maximum debugging for troubleshooting issues"""
        configure_debug(
            log_level=DebugConfig.TRACE,
            console_level=DebugConfig.DEBUG,
            file_level=DebugConfig.TRACE,
            verbose_mode=True,
            performance_mode=True,
            ui_debug_mode=True,
            file_debug_mode=True
        )
        print("🔍 Troubleshooting debug profile activated")
        print("   - Maximum debugging enabled")
        print("   - All events and operations logged")
        print("   - Trace level logging")

def auto_configure_debug():
    """
    Automatically configure debug based on environment variables or command line args
    """
    import sys
    
    # Check environment variables
    debug_profile = os.getenv('UBN_DEBUG_PROFILE', '').lower()
    
    # Check command line arguments
    if '--debug-profile' in sys.argv:
        try:
            idx = sys.argv.index('--debug-profile')
            if idx + 1 < len(sys.argv):
                debug_profile = sys.argv[idx + 1].lower()
        except (IndexError, ValueError):
            pass
    
    # Apply profile
    if debug_profile == 'development' or debug_profile == 'dev':
        DebugProfiles.development()
    elif debug_profile == 'testing' or debug_profile == 'test':
        DebugProfiles.testing()
    elif debug_profile == 'production' or debug_profile == 'prod':
        DebugProfiles.production()
    elif debug_profile == 'performance' or debug_profile == 'perf':
        DebugProfiles.performance()
    elif debug_profile == 'troubleshooting' or debug_profile == 'trouble':
        DebugProfiles.troubleshooting()
    else:
        # Default based on other flags
        if '--debug' in sys.argv or os.getenv('UBN_DEBUG', '').lower() in ('1', 'true', 'yes'):
            DebugProfiles.development()
        elif '--performance' in sys.argv or os.getenv('UBN_PERFORMANCE', '').lower() in ('1', 'true', 'yes'):
            DebugProfiles.performance()
        else:
            DebugProfiles.production()

def print_usage():
    """Print usage information for debug profiles"""
    print("""
UBN Checker Debug Profiles Usage:

Environment Variable:
  export UBN_DEBUG_PROFILE=development
  export UBN_DEBUG_PROFILE=testing
  export UBN_DEBUG_PROFILE=production
  export UBN_DEBUG_PROFILE=performance
  export UBN_DEBUG_PROFILE=troubleshooting

Command Line:
  python app/main.py --debug-profile development
  python app/main.py --debug-profile testing
  python app/main.py --debug-profile production
  python app/main.py --debug-profile performance
  python app/main.py --debug-profile troubleshooting

Legacy Flags (still supported):
  python app/main.py --debug
  python app/main.py --performance

Profile Details:

  development   - Full debugging for development work
                  └─ Trace level logging, all features enabled
  
  testing       - Moderate debugging for testing phases
                  └─ Debug level, performance monitoring, file ops
  
  production    - Minimal logging for production deployment
                  └─ Info level, warnings/errors only to console
  
  performance   - Focus on performance metrics
                  └─ Performance monitoring with standard logging
  
  troubleshooting - Maximum debugging for issue investigation
                    └─ Trace level, all features, verbose mode

Examples:

  # Development mode (full debugging)
  UBN_DEBUG_PROFILE=development python app/main.py
  
  # Testing mode (moderate debugging)
  python app/main.py --debug-profile testing
  
  # Production mode (minimal logging)
  python app/main.py --debug-profile production
  
  # Performance analysis
  UBN_DEBUG_PROFILE=performance python app/main.py
""")

if __name__ == "__main__":
    # If run directly, show usage and test profiles
    import sys
    
    if len(sys.argv) > 1:
        profile = sys.argv[1].lower()
        
        if profile == 'help' or profile == '--help' or profile == '-h':
            print_usage()
        elif profile == 'development' or profile == 'dev':
            DebugProfiles.development()
        elif profile == 'testing' or profile == 'test':
            DebugProfiles.testing()
        elif profile == 'production' or profile == 'prod':
            DebugProfiles.production()
        elif profile == 'performance' or profile == 'perf':
            DebugProfiles.performance()
        elif profile == 'troubleshooting' or profile == 'trouble':
            DebugProfiles.troubleshooting()
        else:
            print(f"Unknown profile: {profile}")
            print_usage()
    else:
        print_usage()
